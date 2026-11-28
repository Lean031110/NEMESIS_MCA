"""B6 — memoria probabilística de identidad (método D del encargo).

Correcciones v2 respecto a la versión auditada:

1. Asignación uno-a-uno: la matriz de posteriors P(mismo | d2, gap) se
   resuelve con algoritmo húngaro y puerta de elegibilidad theta_lo.
   Antes cada detección tomaba su argmax con independencia de las demás,
   y dos detecciones simultáneas podían acabar en la misma instancia.

2. Semántica de ABSTAIN estricta: una abstención NO actualiza el
   prototipo del candidato, NO refresca su antigüedad (last_frame) y NO
   alimenta el canal de instancia del lenguaje. La evidencia se guarda
   como pista provisional (``ProvisionalTrack``) con su distribución de
   candidatos; puede resolverse por evidencia posterior, revisarse si la
   candidata dominante cambia, o descartarse por timeout o fin de
   episodio. Todo el ciclo de vida queda en ``hypothesis_events``.

3. Continuidad entre episodios: tres tipos de memoria explícitos —
   (a) estado temporal de seguimiento (linker + pistas provisionales),
   que se descarta en ``end_episode``; (b) recuerdos persistentes
   (prototipos de instancia, enlaces lingüísticos), que sobreviven;
   (c) hipótesis de reidentificación entre episodios, que son las
   candidatas del matcher con prior decreciente por hueco. Ninguna
   posición se hereda entre episodios; ningún identificador oculto une
   episodios; la reidentificación requiere evidencia perceptiva.

Modelo: posterior aproximado sobre {misma que k_1..k_m, nueva} con
verosimilitudes log-normales ajustadas EN LÍNEA con dos señales sin
etiquetas: pares de continuidad (positivos) y detecciones simultáneas
(negativos garantizados). Umbrales calibrados por regla declarada
(≤2 % de negativos sobre theta_hi; ≥10 % de positivos bajo theta_lo) o
fijos (0.75/0.45) en la ablación sin calibrar.
"""

from __future__ import annotations

import time
from collections import deque
from dataclasses import dataclass, field

import numpy as np

from ..assignment import assign_one_to_one_cost, assign_one_to_one_score
from ..features import augment_features
from ..utils import RunningStats, make_rng
from .base import Decision, HypothesisState, IdentitySystem
from .embedding import ContinuityLinker, EmbeddingTrainer
from .embedding_net import EmbeddingNet
from .naive import frame_feats
from .store import InstanceStore

TOP_M = 3
GAP_HALF_LIFE = 500.0     # frames; vida media del prior de reaparición
COLD = {"mu_s": float(np.log(0.05)), "sig_s": 0.70,
        "mu_d": float(np.log(1.00)), "sig_d": 0.90}
D2_FLOOR_DEFAULT = 1e-4


def _lognorm_pdf(x: float, mu: float, sig: float) -> float:
    if x <= 1e-9:
        x = 1e-9
    lx = np.log(x)
    return float(np.exp(-0.5 * ((lx - mu) / sig) ** 2)
                 / (x * sig * np.sqrt(2 * np.pi)))


@dataclass
class ProvisionalTrack:
    """Pista provisional: evidencia de una abstención SIN confirmación."""
    rel: np.ndarray                 # última posición egocéntrica (episodio actual)
    frame: int                      # frame de la última observación
    episode: int
    candidates: list = field(default_factory=list)   # [(iid, p)]
    n_obs: int = 1
    born_frame: int = 0
    state: str = HypothesisState.PROVISIONAL


class ProbabilisticMemory(IdentitySystem):
    name = "B6_probabilistic"

    def __init__(self, seed: int = 0, policy: str = "replay",
                 capacity: int | None = None, calibrated: bool = True,
                 freeze_after: int | None = None,
                 hypothesis_horizon: int = 45):
        super().__init__()
        self.net = EmbeddingNet(seed=seed)
        self.trainer = EmbeddingTrainer(self.net, policy=policy,
                                        freeze_after=freeze_after, seed=seed + 1)
        self.linker = ContinuityLinker()
        self.store = InstanceStore(capacity=capacity)
        self.rstats = RunningStats(20)
        self.rng_aug = make_rng(seed + 2)
        self.pos_d2: deque = deque(maxlen=256)
        self.neg_d2: deque = deque(maxlen=256)
        self.calibrated = calibrated
        self.mu_s, self.sig_s = COLD["mu_s"], COLD["sig_s"]
        self.mu_d, self.sig_d = COLD["mu_d"], COLD["sig_d"]
        self.d2_floor = D2_FLOOR_DEFAULT
        self.theta_hi, self.theta_lo = 0.75, 0.35
        self.fit_every = 50
        self.hypothesis_horizon = hypothesis_horizon
        # estado temporal del episodio (se descarta en end_episode)
        self.provisional: list[ProvisionalTrack] = []
        self.hypothesis_events: list[dict] = []

    # ------------------------------------------------------------------
    def params_bytes(self) -> int:
        return self.net.n_params * 4

    def end_episode(self) -> None:
        """Frontera de episodio: se limpia el estado temporal (linker,
        frame previo y pistas provisionales); sobrevive solo la memoria
        persistente autorizada (prototipos + lenguaje)."""
        self.linker.end_episode()
        self._prev_feats = None
        self._prev_zfeats = None
        for tr in self.provisional:
            self.hypothesis_events.append({
                "event": "dropped", "reason": "episode_end",
                "frames_waited": self.frame_idx - tr.born_frame,
                "n_obs": tr.n_obs})
        self.provisional = []

    # ------------------------------------------------------------------
    def _fit_models(self) -> None:
        if len(self.pos_d2) >= 30 and len(self.neg_d2) >= 30:
            lp = np.log(np.maximum(np.array(self.pos_d2), 1e-9))
            ln = np.log(np.maximum(np.array(self.neg_d2), 1e-9))
            self.mu_s = max(float(lp.mean()), float(np.log(1e-6)))
            self.sig_s = max(float(lp.std()), 0.30)
            self.mu_d = float(ln.mean())
            self.sig_d = max(float(ln.std()), 0.30)
            self.d2_floor = max(float(np.quantile(self.pos_d2, 0.10)), 1e-6)
        if not self.calibrated:
            self.theta_hi, self.theta_lo = 0.75, 0.45
            return
        if len(self.pos_d2) >= 30 and len(self.neg_d2) >= 30:
            p_pos = np.array([self._posterior_point(d2) for d2 in self.pos_d2])
            p_neg = np.array([self._posterior_point(d2) for d2 in self.neg_d2])
            hi = float(np.quantile(p_neg, 0.98))
            lo = float(np.quantile(p_pos, 0.10))
            self.theta_hi = min(max(hi, 0.55), 0.95)
            self.theta_lo = max(min(lo, 0.35), 0.05)
            if self.theta_lo > self.theta_hi - 0.15:
                self.theta_lo = self.theta_hi - 0.15

    def _posterior_point(self, d2: float, pi: float = 0.5) -> float:
        ls = _lognorm_pdf(max(d2, self.d2_floor), self.mu_s, self.sig_s)
        ld = _lognorm_pdf(max(d2, self.d2_floor), self.mu_d, self.sig_d)
        return pi * ls / max(pi * ls + (1 - pi) * ld, 1e-300)

    def _pair_posterior(self, d2: float, gap: float) -> float:
        """Posterior puntual para la matriz de asignación (prior por hueco)."""
        pi = 1.0 / (1.0 + gap / GAP_HALF_LIFE)
        return self._posterior_point(d2, pi)

    def _top_m_posterior(self, d2_arr: np.ndarray, gaps: np.ndarray):
        """Returns (p_best, best_idx, [(iid_idx, p), ...]) — hipótesis
        competidoras top-m, sin la opción 'nueva'."""
        K = len(d2_arr)
        if K == 0:
            return 0.0, -1, []
        order = np.argsort(d2_arr)
        m = min(TOP_M, K)
        top = order[:m]
        pi_k = np.array([1.0 / (1.0 + gaps[i] / GAP_HALF_LIFE) for i in top])
        pi_new = 1.0
        w = np.concatenate([pi_k, [pi_new]])
        w = w / w.sum()
        ls = np.array([_lognorm_pdf(max(d2_arr[i], self.d2_floor),
                                    self.mu_s, self.sig_s) for i in top])
        ld = np.array([_lognorm_pdf(max(d2_arr[i], self.d2_floor),
                                    self.mu_d, self.sig_d) for i in top])
        logp = []
        for a in range(m):
            lp = np.log(w[a]) + np.log(max(ls[a], 1e-300))
            for b in range(m):
                if b != a:
                    lp += np.log(max(ld[b], 1e-300))
            logp.append(lp)
        lp_new = np.log(w[m]) + sum(np.log(max(ld[b], 1e-300))
                                    for b in range(m))
        logs = np.array(logp + [lp_new])
        logs -= logs.max()
        p = np.exp(logs)
        p = p / p.sum()
        best_slot = int(np.argmax(p[:m]))
        dist = [(int(top[a]), float(p[a])) for a in range(m)]
        return float(p[best_slot]), int(top[best_slot]), dist

    # ------------------------------------------------------------------
    def _abstain_hook(self, dec: Decision, i: int, frame: dict,
                      m_proto, ids, score_row, d2_row) -> Decision:
        """Punto de extensión para B7 (acciones activas)."""
        return dec

    # ------------------------------------------------------------------
    def _decide(self, embs, frame, m_proto, ids) -> list[Decision]:
        """Asignación global uno-a-uno + decisión por posterior COMPETITIVO.

        La matriz de asignación usa el posterior puntual P(mismo|d2, gap)
        (elegibilidad ≥ theta_lo); la decisión usa el posterior top-m
        sobre hipótesis competidoras — es el mecanismo que reconoce que
        dos prototipos gemelos explican la observación igual de bien y
        se abstiene en vez de fundir."""
        decisions: list[Decision] = []
        if len(ids) == 0 or len(embs) == 0:
            for i in range(len(embs)):
                inst = self.store.add(embs[i], self.frame_idx,
                                      frame["t_obs"], frame["episode"])
                decisions.append(Decision(i, "NEW", inst.iid, 0.0))
            return decisions
        gaps_all = np.array(
            [self.frame_idx - self.store.instances[iid].last_frame
             for iid in ids], dtype=float)
        score = [[self._pair_posterior(
                      float(np.sum((m_proto[k] - embs[i]) ** 2)),
                      float(gaps_all[k]))
                  for k in range(len(ids))]
                 for i in range(len(embs))]
        assigned = dict(assign_one_to_one_score(score, self.theta_lo))
        pending_new: list[tuple[int, object]] = []
        for i in range(len(embs)):
            d2_row = [float(np.sum((m_proto[k] - embs[i]) ** 2))
                      for k in range(len(ids))]
            p_best, best_k, dist = self._top_m_posterior(
                np.array(d2_row), gaps_all)
            # distribución de candidatas en términos de iid (no índice)
            dist_iids = tuple((ids[k], p) for (k, p) in dist)
            if i in assigned:
                k = assigned[i]
                # masa competitiva de la candidata asignada por húngaro
                p_k = dict(dist).get(k, 0.0)
                if p_k > self.theta_hi:
                    iid = ids[k]
                    inst = self.store.instances.get(iid)
                    if inst is None:
                        # expulsada por capacidad a mitad de frame: tratar
                        # como nueva (alta diferida al final)
                        pending_new.append((i, p_best))
                        continue
                    inst.update(embs[i])
                    inst.last_frame = self.frame_idx
                    inst.gait.update(frame["detections"][i]["motion"],
                                     frame["detections"][i]["facing"])
                    dec = Decision(i, "MATCH", iid, p_k)
                else:
                    # ABSTAIN: sin identidad confirmada; candidata guardada
                    # como hipótesis. NO se actualiza prototipo ni
                    # last_frame.
                    hyp = dist_iids[0][0] if dist_iids else None
                    dec = Decision(i, "ABSTAIN", None, p_k,
                                   hypothesis=hyp, hyp_dist=dist_iids)
                    dec = self._abstain_hook(dec, i, frame, m_proto, ids,
                                             score[i], d2_row)
            else:
                if p_best < self.theta_lo:
                    pending_new.append((i, p_best))
                    continue
                else:
                    hyp = dist_iids[0][0] if dist_iids else None
                    dec = Decision(i, "ABSTAIN", None, p_best,
                                   hypothesis=hyp, hyp_dist=dist_iids)
                    dec = self._abstain_hook(dec, i, frame, m_proto, ids,
                                             score[i], d2_row)
            decisions.append(dec)
        # altas diferidas: ninguna expulsión LRU puede invalidar la matriz
        # de prototipos de este frame (las NUEVAS se crean al final)
        for i, p_best in pending_new:
            inst = self.store.add(embs[i], self.frame_idx,
                                  frame["t_obs"], frame["episode"])
            decisions.append(Decision(i, "NEW", inst.iid, p_best))
        # restaurar el orden por detección
        decisions.sort(key=lambda d: d.det_idx)
        return decisions

    # ------------------------------------------------------------------
    def _update_provisional(self, frame: dict, decisions: list[Decision],
                            gate: float = 0.9) -> None:
        """Ciclo de vida de las pistas provisionales: resolución por
        confirmación posterior, revisión al cambiar la candidata
        dominante, apertura de nuevas y descarte por timeout."""
        rels = [np.asarray(d["rel"]) for d in frame["detections"]]
        tracks = self.provisional
        # 1) una detección confirmada cerca de la última posición de una
        #    pista la resuelve (la hipótesis se convirtió en recuerdo)
        for d in decisions:
            if not d.committed or d.det_idx >= len(rels):
                continue
            r = rels[d.det_idx]
            best_t, best_d = None, gate
            for idx, tr in enumerate(tracks):
                dist = float(np.linalg.norm(r - tr.rel))
                if dist < best_d:
                    best_t, best_d = idx, dist
            if best_t is not None:
                tr = tracks.pop(best_t)
                self.hypothesis_events.append({
                    "event": "resolved", "to_instance": d.instance,
                    "frames_waited": self.frame_idx - tr.born_frame,
                    "n_obs": tr.n_obs})
        # 2) descarte por timeout (sin evidencia suficiente)
        kept = []
        for tr in tracks:
            if self.frame_idx - tr.frame > self.hypothesis_horizon:
                self.hypothesis_events.append({
                    "event": "dropped", "reason": "timeout",
                    "frames_waited": self.frame_idx - tr.born_frame,
                    "n_obs": tr.n_obs})
            else:
                kept.append(tr)
        tracks = kept
        # 3) las abstenciones actuales refrescan o revisan pistas por
        #    continuidad de posición (asignación uno-a-uno)
        abst = [(d, rels[d.det_idx]) for d in decisions
                if d.action == "ABSTAIN" and d.det_idx < len(rels)]
        matched_abst: set[int] = set()
        if abst and tracks:
            cost = [[float(np.linalg.norm(r - tr.rel)) for tr in tracks]
                    for (_d, r) in abst]
            for (ai, ti) in assign_one_to_one_cost(cost, gate):
                d, r = abst[ai]
                tr = tracks[ti]
                old_top = tr.candidates[0][0] if tr.candidates else None
                if d.hyp_dist:
                    tr.candidates = [(int(a), float(b)) for a, b in d.hyp_dist]
                tr.rel = r
                tr.frame = self.frame_idx
                tr.n_obs += 1
                matched_abst.add(ai)
                new_top = tr.candidates[0][0] if tr.candidates else None
                if old_top is not None and new_top is not None \
                        and new_top != old_top:
                    self.hypothesis_events.append({
                        "event": "revised", "from": int(old_top),
                        "to": int(new_top),
                        "frames_waited": self.frame_idx - tr.born_frame,
                        "n_obs": tr.n_obs})
                if len(tr.candidates) >= 2 \
                        and tr.candidates[0][1] - tr.candidates[1][1] < 0.1:
                    tr.state = HypothesisState.AMBIGUOUS
                else:
                    tr.state = HypothesisState.PROVISIONAL
        # 4) abstenciones sin pista abren una nueva
        for ai, (d, r) in enumerate(abst):
            if ai in matched_abst:
                continue
            tracks.append(ProvisionalTrack(
                rel=r, frame=self.frame_idx, episode=frame["episode"],
                candidates=[(int(a), float(b)) for a, b in (d.hyp_dist or ())],
                born_frame=self.frame_idx))
            self.hypothesis_events.append({
                "event": "opened",
                "n_candidates": len(d.hyp_dist or ())})
        self.provisional = tracks

    # ------------------------------------------------------------------
    def observe(self, frame: dict) -> list[Decision]:
        feats = frame_feats(frame)
        zfeats = []
        for f in feats:
            self.rstats.update(f)
            zfeats.append(self.rstats.z(f))
        self.trainer.observe_frame(self.frame_idx, zfeats)
        embs = [self.net.embed(f) for f in zfeats]
        episode = frame["episode"]
        pairs = self.linker.link(episode, self.frame_idx, frame["detections"])
        prev_zfeats = getattr(self, "_prev_zfeats", None)
        for (pi_, cj) in pairs:
            if prev_zfeats is not None:
                self.trainer.add_pair(prev_zfeats[pi_], zfeats[cj],
                                      self.frame_idx, p_slot=cj,
                                      rng_aug=self.rng_aug)
                self.pos_d2.append(float(np.sum(
                    (embs[cj] - self.net.embed(prev_zfeats[pi_])) ** 2)))
                self.pseudo_pairs.append((self.frame_idx, pi_, cj))
        for a in range(len(zfeats)):
            for b in range(a + 1, len(zfeats)):
                self.neg_d2.append(float(np.sum((embs[a] - embs[b]) ** 2)))
        self._prev_feats = feats
        self._prev_zfeats = zfeats
        self.trainer.maybe_train(self.frame_idx)
        if self.frame_idx % self.fit_every == 0:
            self._fit_models()
        # ---- asignación probabilística uno-a-uno ----
        m_proto, ids = self.store.proto_matrix()
        decisions = self._decide(embs, frame, m_proto, ids)
        self._update_provisional(frame, decisions)
        self.frame_idx += 1
        self.train_ns = getattr(self.trainer, "train_ns_accum", 0)
        self._log(feats, decisions)
        self._feed_language(frame, feats, decisions)
        return decisions
