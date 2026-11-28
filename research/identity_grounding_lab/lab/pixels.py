"""Sonda de percepción desde PÍXELES (prueba separada del encargo nº 11).

El laboratorio principal usa características manuales diseñadas
(appearance_features): sus resultados NO demuestran que un sistema
pequeño aprenda percepción visual desde píxeles. Esta sonda separada
ponde a prueba exactamente eso, con CPU y sin dependencias externas:

* PixelEncoder: CNN diminuta en numpy puro — 8x8x3 → conv 6@3x3 → ReLU
  → maxpool 2x2 → FC 16. 1.048 parámetros (~4,2 KB fp32), muy por
  debajo del presupuesto del encoder del MVP (2.768).
* Entrenamiento triplet en línea con la MISMA señal sin etiquetas que
  B5: positivos = enlaces de continuidad uno-a-uno (la vista actual del
  parche se augmenta UNA vez en espacio de píxeles: ganancia de brillo
  + ruido), negativos = detecciones simultáneas. Sin etiquetas privadas.
* Protocolo idéntico al de B5 (mismo linker, misma regla de umbral por
  punto medio de medianas, mismo reservoir Algorithm R) para que la
  ÚNICA diferencia sea la fuente de la representación: píxeles crudos
  frente a características manuales.

La sonda NO usa el módulo lingüístico (uses_language=False): mide
re-identificación de instancias, no referencia lingüística. No tiene
que ganar; si pierde o cuesta demasiado, se documenta.
"""

from __future__ import annotations

import time
from collections import deque

import numpy as np

from .trackers.base import Decision, IdentitySystem
from .trackers.embedding import ContinuityLinker
from .trackers.store import InstanceStore
from .utils import RunningStats, make_rng

MARGIN = 1.0
MARGIN_REPEL = 1.6
GRAD_CLIP = 5.0
LR = 0.03
DIM_OUT = 16


def augment_patch(patch: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Augmentación en espacio de píxeles (declarada): ganancia de
    canal + ruido gaussiano leve. Se aplica EXACTAMENTE una vez por par
    positivo (dentro de PixelTrainer.add_pair)."""
    x = patch.astype(np.float64) / 255.0
    g = 1.0 + rng.normal(0, 0.05, 3)
    x = x * g
    x = x + rng.normal(0, 0.01, x.shape)
    return np.clip(x * 255.0, 0, 255).astype(np.uint8)


class PixelEncoder:
    """CNN diminuta con backprop manual (numpy puro, CPU)."""

    def __init__(self, seed: int = 0):
        rng = np.random.default_rng(seed)
        self.W1 = rng.normal(0, np.sqrt(2.0 / 27.0), (6, 3, 3, 3))
        self.b1 = np.zeros(6)
        self.W2 = rng.normal(0, np.sqrt(2.0 / 54.0), (54, DIM_OUT))
        self.b2 = np.zeros(DIM_OUT)

    @property
    def n_params(self) -> int:
        return int(self.W1.size + self.b1.size + self.W2.size + self.b2.size)

    # ------------------------------------------------------------------
    @staticmethod
    def _im2col(X: np.ndarray) -> np.ndarray:
        N = X.shape[0]
        patches = np.zeros((N, 36, 27))
        idx = 0
        for i in range(6):
            for j in range(6):
                patches[:, idx, :] = X[:, i:i + 3, j:j + 3, :].reshape(N, -1)
                idx += 1
        return patches

    def forward(self, X: np.ndarray):
        """X: (N,8,8,3) uint8 o float [0,255] -> Z: (N,16)."""
        xf = X.astype(np.float64) / 255.0
        patches = self._im2col(xf)                     # (N,36,27)
        W1f = self.W1.reshape(6, -1)                  # (6,27)
        conv = patches @ W1f.T + self.b1              # (N,36,6)
        pre = conv.reshape(X.shape[0], 6, 6, 6)       # (N,H,W,F)
        rel = np.maximum(pre, 0.0)
        # maxpool 2x2 sobre (H,W) con memoria del argmax para backward
        N = X.shape[0]
        pooled = np.zeros((N, 3, 3, 6))
        self._pool_arg = np.zeros((N, 3, 3, 6, 2), dtype=np.int32)
        ar = np.arange(N)
        for i in range(3):
            for j in range(3):
                block = rel[:, 2 * i:2 * i + 2, 2 * j:2 * j + 2, :]
                flatb = block.reshape(N, 4, 6)
                am = flatb.argmax(axis=1)              # (N,6) en 0..3
                for f in range(6):
                    a = am[:, f]
                    hi = 2 * i + (a // 2)
                    wj = 2 * j + (a % 2)
                    pooled[:, i, j, f] = rel[ar, hi, wj, f]
                    self._pool_arg[:, i, j, f, 0] = hi
                    self._pool_arg[:, i, j, f, 1] = wj
        flat = pooled.reshape(N, -1)                  # (N,54)
        Z = flat @ self.W2 + self.b2                  # (N,16)
        return Z, (xf, patches, pre, flat)

    def embed(self, patch: np.ndarray) -> np.ndarray:
        Z, _ = self.forward(patch.reshape(1, 8, 8, 3))
        return Z[0]

    # ------------------------------------------------------------------
    def _dz_from_triplet(self, Z, i_a, i_p, i_n):
        A, P, Nv = Z[i_a], Z[i_p], Z[i_n]
        dap = float(np.sum((A - P) ** 2))
        dan = float(np.sum((A - Nv) ** 2))
        g = {i_a: np.zeros_like(A), i_p: np.zeros_like(P),
             i_n: np.zeros_like(Nv)}
        loss, active = 0.0, False
        if MARGIN + dap - dan > 0.0:
            loss += MARGIN + dap - dan
            g[i_a] += 2 * (A - P) - 2 * (A - Nv)
            g[i_p] += 2 * (P - A)
            g[i_n] += 2 * (A - Nv)
            active = True
        if MARGIN_REPEL - dan > 0.0:
            loss += MARGIN_REPEL - dan
            g[i_a] += -2 * (A - Nv)
            g[i_n] += 2 * (Nv - A)
            active = True
        if not active:
            return None, 0.0
        return g, loss

    def train_step(self, X: np.ndarray, triplets, lr: float = LR) -> float:
        """Un paso SGD sobre triplets de parches (N,8,8,3)."""
        Z, (xf, patches, pre, flat) = self.forward(X)
        N = X.shape[0]
        gZ = np.zeros_like(Z)
        total, n_active = 0.0, 0
        for (ia, ip, in_) in triplets:
            g, loss = self._dz_from_triplet(Z, ia, ip, in_)
            if g is None:
                continue
            total += loss
            n_active += 1
            for idx, gv in g.items():
                gZ[idx] += gv
        if n_active == 0:
            return 0.0
        gZ /= n_active
        # FC backward
        dW2 = flat.T @ gZ
        db2 = gZ.sum(axis=0)
        dflat = gZ @ self.W2.T                     # (N,54)
        dpooled = dflat.reshape(N, 3, 3, 6)
        # unpool: enrutar al argmax
        drel = np.zeros((N, 6, 6, 6))
        ar = np.arange(N)
        for i in range(3):
            for j in range(3):
                for f in range(6):
                    hi = self._pool_arg[:, i, j, f, 0]
                    wj = self._pool_arg[:, i, j, f, 1]
                    drel[ar, hi, wj, f] += dpooled[:, i, j, f]
        dpre = drel * (pre > 0.0)
        dconv = dpre.reshape(N, 36, 6)
        # contracción sobre (muestra x posición): (6,27)
        dW1f = dconv.reshape(-1, 6).T @ patches.reshape(-1, 27)
        db1 = dconv.sum(axis=(0, 1))
        # clip global
        gnorm = float(np.sqrt(np.sum(dW2 ** 2) + np.sum(db2 ** 2)
                              + np.sum(dW1f ** 2) + np.sum(db1 ** 2)))
        if gnorm > GRAD_CLIP and gnorm > 0:
            s = GRAD_CLIP / gnorm
            dW2, db2, dW1f, db1 = dW2 * s, db2 * s, dW1f * s, db1 * s
        self.W2 -= lr * dW2
        self.b2 -= lr * db2
        self.W1 -= lr * dW1f.reshape(self.W1.shape)
        self.b1 -= lr * db1
        return total / n_active


class PixelTrainer:
    """Entrenador en línea para la sonda de píxeles.

    Misma estructura que EmbeddingTrainer (política replay/continual/
    frozen + reservoir Algorithm R) pero los triplets son de PARQUES
    (8,8,3): ancla = parche del frame anterior sin augmentar; positivo =
    parche actual augmentado EXACTAMENTE una vez (espacio de píxeles);
    negativo = parche simultáneo. Auditoría con los mismos contadores.
    """

    def __init__(self, net: PixelEncoder, policy: str = "replay",
                 freeze_after: int | None = None, seed: int = 0,
                 reservoir_cap: int = 256):
        self.net = net
        self.policy = policy
        self.freeze_after = freeze_after
        self.rng = make_rng(seed)
        self.recent: deque = deque(maxlen=512)
        self.patch_pool: deque = deque(maxlen=25)   # (frame_idx, patches)
        self.train_frames = 0
        self.reservoir_cap = reservoir_cap
        self.reservoir: list = []
        self.n_seen = 0
        self.n_replaced = 0
        self.n_augmentations = 0
        self.n_pos_pairs = 0
        self.n_neg_pairs = 0
        self.train_ns_accum = 0

    def observe_frame(self, frame_idx: int, patches: list) -> None:
        self.patch_pool.append((frame_idx, np.asarray(patches)))

    def add_pair(self, a_patch: np.ndarray, p_patch_raw: np.ndarray,
                 cur_frame_idx: int, p_slot: int | None = None,
                 rng_aug=None) -> None:
        neg = self._sample_negative(cur_frame_idx, p_slot)
        if neg is None:
            return
        p_aug = augment_patch(p_patch_raw, rng_aug or self.rng)
        self.n_augmentations += 1
        self.n_pos_pairs += 1
        self.n_neg_pairs += 1
        trip = (a_patch, p_aug, neg)
        self.recent.append(trip)
        if self.policy == "replay":
            self.n_seen += 1
            k = self.reservoir_cap
            if len(self.reservoir) < k:
                self.reservoir.append(trip)
            else:
                j = int(self.rng.integers(0, self.n_seen))
                if j < k:
                    self.reservoir[j] = trip
                    self.n_replaced += 1

    def _sample_negative(self, frame_idx: int, exclude_slot):
        pool = [p for (fi, p) in self.patch_pool
                if fi == frame_idx and len(p) > 1]
        if pool:
            patches = pool[-1]
            slots = [s for s in range(len(patches)) if s != exclude_slot]
            if not slots:
                return None
            k = slots[int(self.rng.integers(0, len(slots)))]
            return patches[k]
        if self.patch_pool:
            _fi, p = self.patch_pool[-1]
            if len(p) == 0:
                return None
            k = int(self.rng.integers(0, len(p)))
            return p[k]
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
            X = np.stack([np.stack(t) for t in batch]).reshape(-1, 8, 8, 3)
            base = np.arange(192).reshape(64, 3)
            loss += self.net.train_step(X, [tuple(r) for r in base])
        self.train_frames += 1
        self.train_ns_accum += time.process_time_ns() - t0
        return loss / 16.0

    def training_audit(self) -> dict:
        return {"n_pos_pairs": self.n_pos_pairs,
                "n_neg_pairs": self.n_neg_pairs,
                "n_augmentations": self.n_augmentations,
                "reservoir_cap": self.reservoir_cap,
                "reservoir_seen": self.n_seen,
                "reservoir_len": len(self.reservoir),
                "reservoir_replaced": self.n_replaced}


class PixelProbe(IdentitySystem):
    """Sonda B5-pixel: re-identificación aprendiendo la representación
    desde píxeles crudos (sin características manuales)."""
    name = "P1_pixel"
    uses_language = False

    def __init__(self, seed: int = 0, policy: str = "replay"):
        super().__init__()
        self.net = PixelEncoder(seed=seed)
        self.trainer = PixelTrainer(self.net, policy=policy, seed=seed + 1)
        self.linker = ContinuityLinker()
        self.store = InstanceStore()
        self.rstats = RunningStats(DIM_OUT)
        self.rng_aug = make_rng(seed + 2)
        self.pos_d2: deque = deque(maxlen=128)
        self.neg_d2: deque = deque(maxlen=128)
        self.theta2 = 0.25

    def params_bytes(self) -> int:
        return self.net.n_params * 4

    def end_episode(self) -> None:
        self.linker.end_episode()
        self._prev_zfeats = None
        self._prev_patches = None

    def _zfeats(self, patches: list) -> list:
        out = []
        for p in patches:
            f = self.net.embed(p)
            self.rstats.update(f)
            out.append(self.rstats.z(f))
        return out

    def _update_theta(self) -> None:
        if len(self.pos_d2) >= 20 and len(self.neg_d2) >= 20:
            mp = float(np.median(self.pos_d2))
            mn = float(np.median(self.neg_d2))
            self.theta2 = float(np.sqrt(max(mp * mn, 1e-6)))
            self.theta2 = min(max(self.theta2, 0.02), 4.0)

    def observe(self, frame: dict) -> list[Decision]:
        from .assignment import assign_one_to_one_cost
        patches = [d["patch"] for d in frame["detections"]]
        zfeats = self._zfeats(patches)
        self.trainer.observe_frame(self.frame_idx, patches)
        episode = frame["episode"]
        pairs = self.linker.link(episode, self.frame_idx,
                                 frame["detections"])
        prev_zfeats = getattr(self, "_prev_zfeats", None)
        prev_patches = getattr(self, "_prev_patches", None)
        for (pi, cj) in pairs:
            if prev_zfeats is not None and prev_patches is not None:
                self.trainer.add_pair(prev_patches[pi], patches[cj],
                                      self.frame_idx, p_slot=cj,
                                      rng_aug=self.rng_aug)
                self.pos_d2.append(float(np.sum(
                    (zfeats[cj] - prev_zfeats[pi]) ** 2)))
                self.pseudo_pairs.append((self.frame_idx, pi, cj))
        for a in range(len(zfeats)):
            for b in range(a + 1, len(zfeats)):
                self.neg_d2.append(float(np.sum(
                    (zfeats[a] - zfeats[b]) ** 2)))
        self._prev_zfeats = zfeats
        self._prev_patches = patches
        self.trainer.maybe_train(self.frame_idx)
        if self.frame_idx % 25 == 0:
            self._update_theta()
        # asignación uno-a-uno con puerta (húngaro), como B5
        decisions: list[Decision] = []
        m, ids = self.store.proto_matrix()
        if len(ids) == 0 or not zfeats:
            for i in range(len(zfeats)):
                inst = self.store.add(zfeats[i], self.frame_idx,
                                      frame["t_obs"], episode)
                decisions.append(Decision(i, "NEW", inst.iid))
        else:
            cost = [[float(np.sum((m[k] - zfeats[i]) ** 2))
                     for k in range(len(ids))]
                    for i in range(len(zfeats))]
            matched = dict(assign_one_to_one_cost(cost, self.theta2))
            for i in range(len(zfeats)):
                if i in matched:
                    iid = ids[matched[i]]
                    inst = self.store.instances[iid]
                    inst.update(zfeats[i])
                    inst.last_frame = self.frame_idx
                    decisions.append(Decision(i, "MATCH", iid))
                else:
                    inst = self.store.add(zfeats[i], self.frame_idx,
                                          frame["t_obs"], episode)
                    decisions.append(Decision(i, "NEW", inst.iid))
        self.frame_idx += 1
        self.train_ns = getattr(self.trainer, "train_ns_accum", 0)
        self._log(patches, decisions)
        self._feed_language(frame, zfeats, decisions)
        return decisions
