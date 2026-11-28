"""B7 — identificación activa (método E del encargo).

Corrección v2: comparación CONTROLADA del aprendizaje activo. El spike
declaraba el valor de la política activa comparando B7 contra un control
aleatorio en escenarios donde la política casi no se ejercitaba. Ahora:

* Cinco estrategias con el MISMO presupuesto de acciones
  (``max_actions``), el mismo mundo, las mismas semillas emparejadas:
    - 'none'         : nunca actúa (control pasivo ≡ B6).
    - 'random'       : acción uniforme entre las disponibles.
    - 'deterministic': APPROACH a la primera detección incierta del
                       frame en orden de escaneo (control determinista).
    - 'uncertainty'  : reducción esperada de entropía (política del
                       spike, aproximación lineal declarada).
    - 'oracle'       : LÍMITE SUPERIOR retrospectivo. Usa la identidad
                       verdadera SOLO para decidir si la ambigüedad es
                       resoluble por acción (modal-verdad de las
                       candidatas distinta y coincidente con la
                       detección). No es un agente aprendible: acota el
                       beneficio máximo de cualquier política de acción.
* La regla de decisión de identidad es SIEMPRE la de B6: el oráculo
  actúa, no reconoce por arte de magia.

Acciones (costes declarados): APPROACH 1.5 (reduce a la mitad el ruido
de distancia al acercarse), ILLUMINATE 2.0 (congela la deriva de
iluminación 20 ticks), WAIT 0.05.
"""

from __future__ import annotations

import math
from collections import Counter

import numpy as np

from ..contract import ORACLE_TRUTH_KEY
from .base import Decision
from .probabilistic import ProbabilisticMemory

COST_APPROACH = 1.5
COST_ILLUMINATE = 2.0
COST_WAIT = 0.05
VOI_MIN_BITS = 0.05
COOLDOWN_TICKS = 5
MAX_TRIES_PER_INSTANCE = 2
PREDICTED_D2_FACTOR = 0.55   # aproximación declarada de reducción de ruido

STRATEGY_NAMES = {
    "none": "B7_none",
    "random": "B7_random",
    "deterministic": "B7_deterministic",
    "uncertainty": "B7_active",
    "oracle": "B7_oracle",
}


def _entropy(p: float) -> float:
    p = min(max(p, 1e-9), 1 - 1e-9)
    return -(p * math.log2(p) + (1 - p) * math.log2(1 - p))


class ActiveIdentification(ProbabilisticMemory):
    def __init__(self, seed: int = 0, policy: str = "replay",
                 strategy: str = "uncertainty", max_actions: int = 250,
                 random_actions: bool = False, **kw):
        super().__init__(seed=seed, policy=policy, **kw)
        # compatibilidad con la v1: random_actions=True equivale a 'random'
        if random_actions:
            strategy = "random"
        self.strategy = strategy
        self.max_actions = max_actions
        self.name = STRATEGY_NAMES.get(strategy, "B7_active")
        self.action_costs: list[float] = []
        self.n_actions = {"approach": 0, "illuminate": 0, "wait": 0}
        self.n_actions_total = 0
        self.budget_spent = 0.0
        self._last_action_tick = -10**9
        self._tries: dict[int, int] = {}
        self._rng_action = np.random.default_rng(seed * 7919 + 13)
        self._first_abstain_seen = False
        # solo para la estrategia 'oracle' (límite superior retrospectivo)
        self.needs_ground_truth = (strategy == "oracle")
        self._inst_true_votes: dict[int, Counter] = {}
        self._cur_truth: list | None = None
        self._cur_feats: list | None = None
        self._oracle_skipped_unresolvable = 0

    # ------------------------------------------------------------------
    def _budget_left(self) -> bool:
        return self.n_actions_total < self.max_actions

    def _apply_action(self, choice: str, dec: Decision) -> Decision:
        self.n_actions_total += 1
        self._last_action_tick = self.frame_idx
        self.n_actions[choice] += 1
        if choice == "approach":
            self.action_costs.append(COST_APPROACH)
            self.budget_spent += COST_APPROACH
        elif choice == "illuminate":
            self.action_costs.append(COST_ILLUMINATE)
            self.budget_spent += COST_ILLUMINATE
        else:
            self.action_costs.append(COST_WAIT)
            self.budget_spent += COST_WAIT
        if dec.hypothesis is not None:
            self._tries[dec.hypothesis] = \
                self._tries.get(dec.hypothesis, 0) + 1
        return dec

    # ------------------------------------------------------------------
    def _oracle_resolvable(self, dec: Decision) -> bool:
        """Límite superior: ¿la ambigüedad es resoluble por acción?

        Usa la verdad (modal) de las instancias candidatas y la verdad de
        la detección: actuar solo tiene sentido si las candidatas son
        entidades distintas y una de ellas es la correcta.
        """
        if self._cur_truth is None or dec.det_idx >= len(self._cur_truth):
            return False
        cands = [iid for (iid, _p) in (dec.hyp_dist or ())[:2]]
        if len(cands) < 2:
            return False
        truth = self._cur_truth[dec.det_idx]
        modals = []
        for iid in cands:
            votes = self._inst_true_votes.get(iid)
            if not votes:
                return False
            modals.append(votes.most_common(1)[0][0])
        if modals[0] == modals[1]:
            return False          # misma entidad tras ambas candidatas
        return truth in modals

    # ------------------------------------------------------------------
    def _abstain_hook(self, dec: Decision, i: int, frame: dict,
                      m_proto, ids, score_row, d2_row) -> Decision:
        if self.strategy == "none" or not self._budget_left():
            return dec
        if self.frame_idx - self._last_action_tick < COOLDOWN_TICKS:
            return dec
        dets = frame["detections"]
        rel = np.asarray(dets[i]["rel"])
        dist = float(np.linalg.norm(rel))
        tries = self._tries.get(dec.hypothesis if dec.hypothesis is not None
                                else -1, 0)
        if dec.hypothesis is not None and tries >= MAX_TRIES_PER_INSTANCE:
            return dec  # incognoscible: dejar de pagar por ella
        choice = None
        if self.strategy == "random":
            choice = ["approach", "illuminate", "wait"][
                int(self._rng_action.integers(0, 3))]
        elif self.strategy == "deterministic":
            if not self._first_abstain_seen:
                choice = "approach"       # primera incierta del escaneo
            else:
                choice = "wait"
        elif self.strategy == "uncertainty":
            # reducción esperada de entropía: reevaluar el posterior con
            # la distancia del mejor candidato reducida por la acción
            # (aproximación lineal declarada, PREDICTED_D2_FACTOR)
            d2 = None
            if dec.hypothesis is not None and dec.hypothesis in ids:
                k = ids.index(dec.hypothesis)
                d2 = d2_row[k] if d2_row and k < len(d2_row) else None
            if d2 is not None and dec.p >= 0:
                p_after = self._posterior_point(
                    max(d2 * PREDICTED_D2_FACTOR, 1e-9), 0.5)
                dH = _entropy(min(max(dec.p, 1e-9), 1 - 1e-9)) - \
                    _entropy(min(max(p_after, 1e-9), 1 - 1e-9))
            else:
                dH = 0.0
            tb = abs(float(self._cur_feats[i][18])) \
                if self._cur_feats is not None and i < len(self._cur_feats) \
                else 0.0
            if dist > 5.0 and dH > VOI_MIN_BITS:
                choice = "approach"
            elif tb > 0.12:
                choice = "illuminate"
            else:
                choice = "wait"
        elif self.strategy == "oracle":
            if not self._oracle_resolvable(dec):
                self._oracle_skipped_unresolvable += 1
                return dec
            choice = "approach" if dist > 3.0 else "wait"
        if choice is None:
            return dec
        self._first_abstain_seen = True
        if choice == "approach":
            self.action_request = {"approach": rel}
        elif choice == "illuminate":
            self.action_request = {"illuminate": True}
        self._apply_action(choice, dec)
        return dec

    # ------------------------------------------------------------------
    def observe(self, frame: dict):
        from .naive import frame_feats as ff
        self._cur_feats = ff(frame)
        self._cur_truth = frame.get(ORACLE_TRUTH_KEY)
        self.action_request = None
        self._first_abstain_seen = False
        decisions = super().observe(frame)
        # votos de verdad para la estrategia oracle (retrospectivo)
        if self._cur_truth is not None:
            for d in decisions:
                if d.committed and d.det_idx < len(self._cur_truth):
                    self._inst_true_votes.setdefault(d.instance, Counter())[
                        self._cur_truth[d.det_idx]] += 1
        return decisions

    # ------------------------------------------------------------------
    def stats(self) -> dict:
        s = super().stats()
        s["strategy"] = self.strategy
        s["action_costs_total"] = float(sum(self.action_costs))
        s["n_actions"] = dict(self.n_actions)
        s["n_actions_total"] = self.n_actions_total
        s["max_actions"] = self.max_actions
        s["budget_spent"] = float(self.budget_spent)
        s["cost_per_decision"] = (float(sum(self.action_costs))
                                  / max(self.n_decisions, 1))
        if self.strategy == "oracle":
            s["oracle_skipped_unresolvable"] = self._oracle_skipped_unresolvable
        return s
