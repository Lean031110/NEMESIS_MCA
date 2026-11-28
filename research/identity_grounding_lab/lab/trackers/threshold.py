"""B3 — matcher de umbral estático sobre características perceptivas crudas.

Réplica del diseño de claves generadas por el agente (ARCHITECTURE §4.5)
con umbrales fijos sin calibrar. Dos variantes:

* variante de distancia: prototipo más cercano en el espacio crudo
  z-normalizado; MATCH si la distancia < theta. v2: asignación uno-a-uno
  global (húngaro) con puerta theta — antes cada detección tomaba su
  argmin con independencia del resto.
* variante hash (`B3_hash`): coincidencia EXACTA del hash de
  características cuantizadas — el análogo directo de
  `iid = (counter, sha256(F_0..2))`.
"""

from __future__ import annotations

import numpy as np

from ..assignment import assign_one_to_one_cost
from ..utils import RunningStats
from .base import Decision, IdentitySystem
from .naive import frame_feats
from .store import InstanceStore


class StaticThreshold(IdentitySystem):
    name = "B3_static_threshold"

    def __init__(self, theta: float = 3.0):
        super().__init__()
        self.theta = theta
        self.store = InstanceStore()
        self.rstats = RunningStats(20)
        self.name = f"B3_static_theta{theta:g}"

    def observe(self, frame: dict) -> list[Decision]:
        feats = frame_feats(frame)
        decisions = []
        for f in feats:
            self.rstats.update(f)
        m, ids = self.store.proto_matrix()
        if len(ids) == 0 or self.rstats.n <= 1 or not feats:
            for i, f in enumerate(feats):
                inst = self.store.add(f, self.frame_idx, frame["t_obs"],
                                      frame["episode"])
                decisions.append(Decision(i, "NEW", inst.iid))
        else:
            zs = [self.rstats.z(f) for f in feats]
            zm = (m - self.rstats.mean) / self.rstats.std
            cost = [[float(np.linalg.norm(zm[k] - zs[i]))
                     for k in range(len(ids))]
                    for i in range(len(feats))]
            matched = dict(assign_one_to_one_cost(cost, self.theta))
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
                    decisions.append(Decision(i, "MATCH", iid))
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


class HashKeyMatcher(IdentitySystem):
    """Coincidencia exacta por hash de características cuantizadas
    (análogo del `iid` del proyecto)."""
    name = "B3_hash"

    def __init__(self, q: float = 0.02):
        super().__init__()
        self.q = q
        self.table: dict[tuple, int] = {}
        self.counter = 0

    def _key(self, f: np.ndarray) -> tuple:
        return tuple(np.round(f / self.q).astype(int))

    def observe(self, frame: dict) -> list[Decision]:
        feats = frame_feats(frame)
        decisions = []
        # uno-a-uno por construcción: claves distintas dentro del frame;
        # si dos detecciones comparten clave (imágenes cuantizadas iguales),
        # la primera la ocupa y la segunda abre instancia nueva
        used_keys: set[tuple] = set()
        for i, f in enumerate(feats):
            k = self._key(f)
            if k in self.table and k not in used_keys:
                used_keys.add(k)
                decisions.append(Decision(i, "MATCH", self.table[k]))
            else:
                used_keys.add(k)
                self.table[k] = self.counter
                decisions.append(Decision(i, "NEW", self.counter))
                self.counter += 1
        self.frame_idx += 1
        self._log(feats, decisions)
        self._feed_language(frame, feats, decisions)
        return decisions
