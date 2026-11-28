"""Baselines ingenuos.

B1 AlwaysNew: cada detección es una instancia nueva. Nunca fusiona — el
   suelo de falsas separaciones y la prueba de que la identidad no sale
   gratis.
B2 GreedyMerge: asigna cada detección a la instancia más cercana en el
   espacio de características crudas, SIN umbral (fusiona a lo largo del
   tiempo). v2: dentro de un frame la asignación es uno-a-uno (húngaro
   sin puerta): la fusión indiscriminada sigue existiendo ENTRE frames,
   que es el comportamiento que este suelo debe exhibir, pero dos
   detecciones simultáneas ya no pueden caer en la misma instancia
   (restricción estructural del encargo).
"""

from __future__ import annotations

import numpy as np

from ..assignment import assign_one_to_one_cost
from ..features import appearance_features
from ..utils import RunningStats
from .base import Decision, IdentitySystem
from .store import InstanceStore


def frame_feats(frame: dict) -> list[np.ndarray]:
    return [appearance_features(d["patch"], d["apparent_size"])
            for d in frame["detections"]]


class AlwaysNew(IdentitySystem):
    name = "B1_always_new"

    def __init__(self):
        super().__init__()
        self.store = InstanceStore()

    def observe(self, frame: dict) -> list[Decision]:
        feats = frame_feats(frame)
        decisions = []
        for i, f in enumerate(feats):
            inst = self.store.add(f, self.frame_idx, frame["t_obs"],
                                  frame["episode"])
            decisions.append(Decision(i, "NEW", inst.iid))
        self.frame_idx += 1
        self._log(feats, decisions)
        self._feed_language(frame, feats, decisions)
        return decisions


class GreedyMerge(IdentitySystem):
    name = "B2_greedy_merge"

    def __init__(self):
        super().__init__()
        self.store = InstanceStore()
        self.rstats = RunningStats(20)

    def observe(self, frame: dict) -> list[Decision]:
        feats = frame_feats(frame)
        decisions = []
        m, ids = self.store.proto_matrix()
        for f in feats:
            self.rstats.update(f)
        if len(ids) == 0 or self.rstats.n <= 1 or not feats:
            for i, f in enumerate(feats):
                inst = self.store.add(f, self.frame_idx, frame["t_obs"],
                                      frame["episode"])
                decisions.append(Decision(i, "NEW", inst.iid))
        else:
            zm = np.stack([self.rstats.z(np.asarray(p)) for p in m])
            zs = [self.rstats.z(f) for f in feats]
            cost = [[float(np.linalg.norm(zm[k] - zs[i]))
                     for k in range(len(ids))]
                    for i in range(len(feats))]
            # sin puerta: la mejor asignación uno-a-uno global siempre se
            # acepta (infinito = sin rechazo) para este suelo de fusión
            matched = dict(assign_one_to_one_cost(cost, float("inf")))
            pending_new: list[int] = []
            for i in range(len(feats)):
                if i in matched:
                    iid = ids[matched[i]]
                    inst = self.store.instances.get(iid)
                    if inst is None:
                        pending_new.append(i)
                        continue
                    inst.update(feats[i])
                    inst.last_frame = self.frame_idx
                    d = float(cost[i][matched[i]])
                    decisions.append(Decision(i, "MATCH", iid,
                                              1.0 - min(d / 10.0, 1.0)))
                else:
                    pending_new.append(i)
            for i in pending_new:
                inst = self.store.add(feats[i], self.frame_idx,
                                      frame["t_obs"], frame["episode"])
                decisions.append(Decision(i, "NEW", inst.iid))
            decisions.sort(key=lambda d: d.det_idx)
        self.frame_idx += 1
        self._log(feats, decisions)
        self._feed_language(frame, feats, decisions)
        return decisions
