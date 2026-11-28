"""Oráculo — techo de evaluación (NO es un competidor).

Recibe la identidad verdadera por el canal exclusivo ``oracle_view``
(lab/contract.py), que el runner construye SOLO para sistemas con
``needs_ground_truth = True`` después de validar el frame público.
Existe para acotar el espacio de métricas y medir el techo del módulo
lingüístico cuando la identidad es perfecta. Sus números nunca se usan
como evidencia de capacidad aprendida.
"""

from __future__ import annotations

from ..contract import ORACLE_TRUTH_KEY
from .base import Decision, IdentitySystem
from .naive import frame_feats
from .store import InstanceStore


class Oracle(IdentitySystem):
    name = "ORACLE"
    needs_ground_truth = True

    def __init__(self):
        super().__init__()
        self.store = InstanceStore()
        self._true2inst: dict[int, int] = {}

    def observe(self, frame: dict) -> list[Decision]:
        feats = frame_feats(frame)
        true_ids = frame[ORACLE_TRUTH_KEY]
        decisions = []
        for i, tid in enumerate(true_ids):
            if tid not in self._true2inst:
                inst = self.store.add(feats[i], self.frame_idx,
                                      frame["t_obs"], frame["episode"])
                self._true2inst[tid] = inst.iid
                decisions.append(Decision(i, "NEW", inst.iid, 1.0))
            else:
                iid = self._true2inst[tid]
                self.store.instances[iid].update(feats[i])
                decisions.append(Decision(i, "MATCH", iid, 1.0))
        self.frame_idx += 1
        self._log(feats, decisions)
        self._feed_language(frame, feats, decisions)
        return decisions
