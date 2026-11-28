"""B5 — métrica compacta aprendida con entrenamiento contrastivo
autónomo (señal 100 % observable).

Correcciones v2 respecto a la versión auditada:

1. ``ContinuityLinker``: enlaces uno-a-uno por algoritmo húngaro con
   puerta (antes: greedy por detección → dos detecciones podían enlazar
   al mismo slot anterior) y reinicio explícito en la frontera de
   episodio (antes: el estado ``prev`` sobrevivía al cambio de episodio y
   generaba falsas continuidades por posición).

2. ``EmbeddingTrainer``: la augmentación se aplica EXACTAMENTE UNA vez
   por par positivo (antes se aplicaba dos veces: una en el llamador y
   otra dentro de ``add_pair``). El reservoir es ahora Algorithm R real
   (Vitter 1985): cada triple visto tiene probabilidad k/n de sustituir
   a uno almacenado una vez lleno; antes solo se conservaban los primeros
   256 ejemplos aunque la documentación dijera "reservoir". Se registran
   contadores de auditoría (n_seen / n_replaced / n_augmentations).

3. Definición declarada de pares: positivo = enlace de continuidad
   uno-a-uno entre frames consecutivos del MISMO episodio (la vista
   actual se augmenta una vez); negativo = otra detección del MISMO
   frame (la simultaneidad demuestra entidad distinta). Ninguna etiqueta
   privada entra en el entrenamiento; las vistas augmentadas jamás se
   almacenan como instancias independientes (los prototipos del
   ``InstanceStore`` provienen solo de detecciones reales).

El matcher es vecino más cercano a prototipo con umbral
calibrado (regla declarada: punto medio geométrico entre las medianas de
distancias positivas y negativas), con asignación global uno-a-uno.
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field

import numpy as np

from ..assignment import assign_one_to_one_cost
from ..features import augment_features
from ..utils import RunningStats, make_rng
from .base import Decision, IdentitySystem
from .embedding_net import EmbeddingNet
from .naive import frame_feats
from .store import InstanceStore


class ContinuityLinker:
    """Enlaces de continuidad por posición, DENTRO del episodio y uno-a-uno.

    Estado temporal de seguimiento (tipo 1 de los tres tipos de memoria):
    se descarta en cada frontera de episodio mediante ``end_episode()``.
    Las posiciones nunca se heredan entre episodios.
    """

    def __init__(self, gate: float = 0.9):
        self.gate = gate
        # (episode, frame_idx, rels); None = sin estado (inicio de episodio)
        self.prev: tuple | None = None
        self.n_links = 0

    def link(self, episode: int, frame_idx: int,
             detections: list[dict]) -> list[tuple[int, int]]:
        """Devuelve [(prev_slot, cur_slot)] con unicidad en ambos lados."""
        rels = [np.asarray(d["rel"]) for d in detections]
        pairs: list[tuple[int, int]] = []
        if (self.prev is not None and self.prev[0] == episode
                and frame_idx - self.prev[1] == 1):
            prev_rels = self.prev[2]
            cost = [[float(np.linalg.norm(r - pr)) for pr in prev_rels]
                    for r in rels]
            for (j, i) in assign_one_to_one_cost(cost, self.gate):
                pairs.append((i, j))      # (prev_slot, cur_slot)
                self.n_links += 1
        self.prev = (episode, frame_idx, rels)
        return pairs

    def end_episode(self) -> None:
        """Reinicio del estado temporal: sin esto, el último frame del
        episodio N puede enlazar por posición con el primero del N+1."""
        self.prev = None


class EmbeddingTrainer:
    """Entrenamiento triple en línea con reservoir Algorithm R.

    Par positivo (declaración): detección enlazada del frame t-1 (ancla,
    sin augmentar) + detección actual (augmentada EXACTAMENTE una vez).
    Par negativo: otra detección simultánea del frame t.
    """

    def __init__(self, net: EmbeddingNet, policy: str = "replay",
                 freeze_after: int | None = None, seed: int = 0,
                 reservoir_cap: int = 256):
        self.net = net
        self.policy = policy            # 'replay' | 'continual' | 'frozen'
        self.freeze_after = freeze_after
        self.rng = make_rng(seed)
        self.recent: deque = deque(maxlen=512)
        self.frame_pool: deque = deque(maxlen=25)   # (frame_idx, feats)
        self.train_frames = 0
        # --- reservoir Algorithm R (Vitter 1985) ---
        self.reservoir_cap = reservoir_cap
        self.reservoir: list = []
        self.n_seen = 0        # triples ofrecidos al reservoir
        self.n_replaced = 0    # sustituciones realizadas
        # --- auditoría de augmentación y pares ---
        self.n_augmentations = 0
        self.n_pos_pairs = 0
        self.n_neg_pairs = 0
        self.train_ns_accum = 0

    # ------------------------------------------------------------------
    def observe_frame(self, frame_idx: int, feats: list[np.ndarray]) -> None:
        self.frame_pool.append((frame_idx, np.asarray(feats)))

    def add_pair(self, a_feat: np.ndarray, p_feat_raw: np.ndarray,
                 cur_frame_idx: int, p_slot: int | None = None,
                 rng_aug=None) -> None:
        """a_feat: features del frame anterior; p_feat_raw: features
        actuales SIN augmentar (la augmentación ocurre exactamente aquí)."""
        neg = self._sample_negative(cur_frame_idx, p_slot)
        if neg is None:
            return
        p_aug = augment_features(p_feat_raw, rng_aug or self.rng)
        self.n_augmentations += 1
        self.n_pos_pairs += 1
        self.n_neg_pairs += 1
        trip = (np.asarray(a_feat, dtype=np.float32),
                np.asarray(p_aug, dtype=np.float32),
                np.asarray(neg, dtype=np.float32))
        self.recent.append(trip)
        if self.policy == "replay":
            self._reservoir_add(trip)

    def _reservoir_add(self, trip) -> None:
        """Algorithm R: prob. k/n de sustituir una vez lleno el buffer."""
        self.n_seen += 1
        k = self.reservoir_cap
        if len(self.reservoir) < k:
            self.reservoir.append(trip)
        else:
            j = int(self.rng.integers(0, self.n_seen))
            if j < k:
                self.reservoir[j] = trip
                self.n_replaced += 1

    def _sample_negative(self, frame_idx: int,
                         exclude_slot: int | None = None):
        pool = [f for (fi, f) in self.frame_pool
                if fi == frame_idx and len(f) > 1]
        if pool:
            feats = pool[-1]
            slots = [s for s in range(len(feats)) if s != exclude_slot]
            if not slots:
                return None
            k = slots[int(self.rng.integers(0, len(slots)))]
            return feats[k]
        if self.frame_pool:
            fi, f = self.frame_pool[-1]
            if len(f) == 0:
                return None
            k = int(self.rng.integers(0, len(f)))
            return f[k]
        return None

    def maybe_train(self, frame_idx: int) -> float:
        if self.policy == "frozen" and self.freeze_after is not None \
                and frame_idx > self.freeze_after:
            return 0.0
        if frame_idx % 25 != 0 or len(self.recent) < 64:
            return 0.0
        src = list(self.recent)
        if self.policy == "replay" and self.reservoir:
            src = src + list(self.reservoir)
        t0 = time.process_time_ns()
        loss = 0.0
        for _ in range(16):
            idx = self.rng.integers(0, len(src), size=64)
            batch = [src[i] for i in idx]
            X = np.stack([np.stack(t) for t in batch]).reshape(-1, 20)
            base = np.arange(192).reshape(64, 3)
            triplets = [tuple(row) for row in base]
            loss += self.net.train_step(X, triplets)
        self.train_frames += 1
        self.train_ns_accum += time.process_time_ns() - t0
        return loss / 16.0

    # ------------------------------------------------------------------
    def training_audit(self) -> dict:
        return {
            "n_pos_pairs": self.n_pos_pairs,
            "n_neg_pairs": self.n_neg_pairs,
            "n_augmentations": self.n_augmentations,
            "reservoir_cap": self.reservoir_cap,
            "reservoir_seen": self.n_seen,
            "reservoir_len": len(self.reservoir),
            "reservoir_replaced": self.n_replaced,
        }


class EmbeddingThreshold(IdentitySystem):
    name = "B5_embedding"

    def __init__(self, seed: int = 0, policy: str = "replay"):
        super().__init__()
        self.net = EmbeddingNet(seed=seed)
        self.trainer = EmbeddingTrainer(self.net, policy=policy, seed=seed + 1)
        self.linker = ContinuityLinker()
        self.store = InstanceStore()
        self.rstats = RunningStats(20)
        self.rng_aug = make_rng(seed + 2)
        self.pos_d2: deque = deque(maxlen=128)
        self.neg_d2: deque = deque(maxlen=128)
        self.theta2 = 0.25

    # ------------------------------------------------------------------
    def params_bytes(self) -> int:
        return self.net.n_params * 4

    def end_episode(self) -> None:
        """Limpieza del estado temporal (linker + frame anterior)."""
        self.linker.end_episode()
        self._prev_feats = None
        self._prev_zfeats = None

    def _zfeats(self, feats: list[np.ndarray]) -> list[np.ndarray]:
        out = []
        for f in feats:
            self.rstats.update(f)
            out.append(self.rstats.z(f))
        return out

    def _update_theta(self) -> None:
        if len(self.pos_d2) >= 20 and len(self.neg_d2) >= 20:
            mp = float(np.median(self.pos_d2))
            mn = float(np.median(self.neg_d2))
            self.theta2 = float(np.sqrt(max(mp * mn, 1e-6)))
            self.theta2 = min(max(self.theta2, 0.02), 2.0)

    # ------------------------------------------------------------------
    def observe(self, frame: dict) -> list[Decision]:
        feats = frame_feats(frame)
        zfeats = self._zfeats(feats)
        self.trainer.observe_frame(self.frame_idx, zfeats)
        embs = [self.net.embed(f) for f in zfeats]
        episode = frame["episode"]
        # pseudo-pares para entrenamiento (señal observable, uno-a-uno)
        pairs = self.linker.link(episode, self.frame_idx,
                                 frame["detections"])
        prev_feats = getattr(self, "_prev_feats", None)
        prev_zfeats = getattr(self, "_prev_zfeats", None)
        for (pi, cj) in pairs:
            if prev_zfeats is not None and prev_feats is not None:
                # augmentación UNA vez, dentro del trainer (v2)
                self.trainer.add_pair(prev_zfeats[pi], zfeats[cj],
                                      self.frame_idx, p_slot=cj,
                                      rng_aug=self.rng_aug)
                self.pos_d2.append(float(np.sum(
                    (embs[cj] - self.net.embed(prev_zfeats[pi])) ** 2)))
                self.pseudo_pairs.append((self.frame_idx, pi, cj))
        # negativos de simultaneidad
        for a in range(len(zfeats)):
            for b in range(a + 1, len(zfeats)):
                self.neg_d2.append(float(np.sum((embs[a] - embs[b]) ** 2)))
        self._prev_feats = feats
        self._prev_zfeats = zfeats
        self.trainer.maybe_train(self.frame_idx)
        if self.frame_idx % 25 == 0:
            self._update_theta()
        # ---- asignación uno-a-uno con puerta (húngaro) ----
        decisions: list[Decision] = []
        m, ids = self.store.proto_matrix()
        if len(ids) == 0 or len(embs) == 0:
            for i in range(len(embs)):
                inst = self.store.add(embs[i], self.frame_idx,
                                      frame["t_obs"], episode)
                decisions.append(Decision(i, "NEW", inst.iid))
        else:
            cost = [[float(np.sum((m[k] - embs[i]) ** 2)) for k in range(len(ids))]
                    for i in range(len(embs))]
            matched = dict(assign_one_to_one_cost(cost, self.theta2))
            pending_new: list[int] = []
            for i in range(len(embs)):
                if i in matched:
                    iid = ids[matched[i]]
                    inst = self.store.instances.get(iid)
                    if inst is None:
                        # expulsada por capacidad a mitad de frame
                        pending_new.append(i)
                        continue
                    inst.update(embs[i])
                    inst.last_frame = self.frame_idx
                    inst.gait.update(frame["detections"][i]["motion"],
                                     frame["detections"][i]["facing"])
                    decisions.append(Decision(i, "MATCH", iid))
                else:
                    pending_new.append(i)
            # altas diferidas (evita invalidar la matriz con expulsiones)
            for i in pending_new:
                inst = self.store.add(embs[i], self.frame_idx,
                                      frame["t_obs"], episode)
                decisions.append(Decision(i, "NEW", inst.iid))
            decisions.sort(key=lambda d: d.det_idx)
        self.frame_idx += 1
        self.train_ns = getattr(self.trainer, "train_ns_accum", 0)
        self._log(feats, decisions)
        self._feed_language(frame, feats, decisions)
        return decisions
