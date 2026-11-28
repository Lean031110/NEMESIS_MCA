"""B4 — seguimiento espacio-temporal (método C del encargo).

Predicción de velocidad constante con puerta de Mahalanobis sobre la
posición egocéntrica, combinada con distancia de apariencia cruda. Sin
aprendizaje, sin abstención: el tracker clásico estilo SORT reducido.

v2: la asociación es global uno-a-uno (húngaro) sobre la matriz de
costes, con la misma semántica de puerta que antes. El estado de
posición se invalida en las fronteras de episodio (las posiciones no son
comparables entre episodios); la memoria de apariencia sobrevive.
"""

from __future__ import annotations

import numpy as np

from ..assignment import assign_one_to_one_cost
from ..utils import RunningStats
from .base import Decision, IdentitySystem
from .naive import frame_feats
from .store import InstanceStore

GATE2 = 9.0          # puerta Mahalanobis^2 (chi2, 2 gdl, ~0.99)
PROC_NOISE = 0.35    # ruido de proceso de posición por segundo
W_APP = 1.0          # peso de la distancia de apariencia
W_MOT = 1.5          # peso de sqrt(Mahalanobis)
COST_MAX = 4.0       # umbral de asignación a priori


class SpatioTemporal(IdentitySystem):
    name = "B4_spatiotemporal"

    def __init__(self, cost_max: float = COST_MAX):
        super().__init__()
        self.cost_max = cost_max
        self.store = InstanceStore()
        self.rstats = RunningStats(20)

    def end_episode(self) -> None:
        """Estado temporal: las posiciones estimadas no se heredan entre
        episodios (solo la memoria de apariencia sobrevive)."""
        for inst in self.store.instances.values():
            inst.has_pos = False
            inst.pos = None

    def observe(self, frame: dict) -> list[Decision]:
        feats = frame_feats(frame)
        dets = frame["detections"]
        t_obs = frame["t_obs"]
        zs = []
        for f in feats:
            self.rstats.update(f)
            zs.append(self.rstats.z(f))
        candidates: list[tuple[float, int, int]] = []   # (cost, det, inst)
        m, ids = self.store.proto_matrix()
        if ids and self.rstats.n > 1:
            zm = (m - self.rstats.mean) / self.rstats.std
            for i in range(len(dets)):
                d_app = np.linalg.norm(zm - zs[i], axis=1)
                rel = np.asarray(dets[i]["rel"])
                for k, iid in enumerate(ids):
                    inst = self.store.instances[iid]
                    if not inst.has_pos:
                        continue
                    gap = max(t_obs - inst.last_t_obs, 0.1)
                    pred = inst.pos + inst.vel * gap
                    cov = PROC_NOISE ** 2 * gap + 0.04
                    diff = rel - pred
                    maha = float(diff @ diff / cov)
                    if maha > GATE2:
                        continue
                    cost = W_APP * float(d_app[k]) + W_MOT * np.sqrt(maha)
                    if cost <= self.cost_max:
                        candidates.append((cost, i, iid))
        # asignación global uno-a-uno sobre los pares admisibles
        pairs = self._greedy_one_to_one(candidates, self.cost_max)
        assigned = {i: iid for (i, iid) in pairs}
        decisions = []
        for i in range(len(dets)):
            f = feats[i]
            rel = np.asarray(dets[i]["rel"])
            if i in assigned:
                iid = assigned[i]
                inst = self.store.instances[iid]
                inst.update(f)
                mot = np.asarray(dets[i]["motion"])
                inst.pos = rel.copy()
                inst.vel = 0.7 * inst.vel + 0.3 * mot
                inst.last_t_obs = t_obs
                inst.last_frame = self.frame_idx
                decisions.append(Decision(i, "MATCH", iid))
            else:
                inst = self.store.add(f, self.frame_idx, t_obs,
                                      frame["episode"])
                inst.pos = rel.copy()
                inst.vel = np.asarray(dets[i]["motion"])
                inst.has_pos = True
                inst.last_t_obs = t_obs
                decisions.append(Decision(i, "NEW", inst.iid))
        self.frame_idx += 1
        self._log(feats, decisions)
        self._feed_language(frame, feats, decisions)
        return decisions

    # ------------------------------------------------------------------
    @staticmethod
    def _greedy_one_to_one(candidates: list[tuple[float, int, int]],
                           gate: float):
        """Húngaro sobre los pares dentro de puerta. Los pares admisibles
        son pocos; se construye la submatriz y se resuelve globalmente."""
        if not candidates:
            return []
        dets = sorted({c[1] for c in candidates})
        insts = sorted({c[2] for c in candidates})
        di = {d: n for n, d in enumerate(dets)}
        ii = {k: n for n, k in enumerate(insts)}
        BIG = 1e18
        cost = [[BIG] * len(insts) for _ in range(len(dets))]
        for (c, d, k) in candidates:
            cost[di[d]][ii[k]] = c
        pairs = assign_one_to_one_cost(cost, gate)
        return [(dets[a], insts[b]) for (a, b) in pairs]
