"""Interfaz común de los sistemas de identidad + semántica estricta de
ABSTAIN (corrección crítica nº 3).

Contrato de decisión v2
-----------------------
``Decision.instance`` es la identidad CONFIRMADA y es ``None`` siempre que
``action == 'ABSTAIN'``. La hipótesis candidata de una abstención viaja en
campos separados (``hypothesis``, ``hyp_dist``) y NUNCA se convierte en
asociación semántica confirmada:

* MATCH/NEW  -> compromiso: ``instance`` fijado, el módulo lingüístico
  puede aprender de la detección correspondiente.
* ABSTAIN    -> sin identidad confirmada. Se puede guardar la observación
  como hipótesis provisional (candidato + distribución), no se actualiza
  el prototipo, no se refresca la antigüedad del candidato y no se
  alimenta el canal de instancia del lenguaje.

Estados de memoria distinguibles (``HypothesisState``): recuerdo
confirmado, hipótesis provisional, identidad desconocida, conflicto entre
recuerdos e identidad ambigua.
"""

from __future__ import annotations

from dataclasses import dataclass, field

import numpy as np

from ..language import WordGrounding


class HypothesisState:
    """Estados epistémicos de una asociación identidad-observación."""
    CONFIRMED = "CONFIRMED"        # recuerdo confirmado (MATCH/NEW)
    PROVISIONAL = "PROVISIONAL"    # hipótesis provisional (ABSTAIN)
    UNKNOWN = "UNKNOWN"            # identidad desconocida
    CONFLICT = "CONFLICT"          # conflicto entre recuerdos
    AMBIGUOUS = "AMBIGUOUS"        # identidad ambigua (candidatas empate)


@dataclass
class Decision:
    """Decisión de identidad para una detección.

    det_idx:      índice de la detección dentro del frame.
    action:       'MATCH' | 'NEW' | 'ABSTAIN'.
    instance:     identidad confirmada; None si y solo si action == 'ABSTAIN'.
    p:            posterior declarado de la decisión (-1 si no hay).
    hypothesis:   mejor candidata en la abstención (None si sin candidatos).
    hyp_dist:     ((iid, p), ...) distribución de candidatas en la abstención.
    """
    det_idx: int
    action: str
    instance: int | None = None
    p: float = -1.0
    hypothesis: int | None = None
    hyp_dist: tuple = field(default_factory=tuple)

    @property
    def committed(self) -> bool:
        return self.action in ("MATCH", "NEW") and self.instance is not None


class IdentitySystem:
    """Clase base. ``observe`` recibe un frame PÚBLICO (detections +
    audibles + queries sin respuestas), nunca ground truth.

    Ciclo de vida de episodios: ``end_episode()`` debe limpiar TODO el
    estado temporal de seguimiento (posiciones, linker, pistas
    provisionales). Solo la memoria persistente autorizada (instancias de
    apariencia, enlaces lingüísticos) sobrevive a la frontera.
    """

    name = "base"
    uses_language = True
    needs_ground_truth = False   # solo ORACLE y la estrategia 'oracle' de E9

    def __init__(self):
        self.language = WordGrounding()
        self.cpu_ns = 0
        self.train_ns = 0
        self.n_decisions = 0
        self.n_abstentions = 0
        self.frame_idx = 0
        # (frame_idx, det_idx, instance|None, hypothesis|None, action)
        self.assignments: list[tuple] = []
        self.pseudo_pairs: list[tuple] = []  # (frame_idx, det_prev, det_cur)
        self.action_request: dict | None = None
        self._last_feats: list[np.ndarray] | None = None
        self._last_assignments: list = []

    # ------------------------------------------------------------------
    def observe(self, frame: dict) -> list[Decision]:
        raise NotImplementedError

    def end_episode(self) -> None:
        """Limpieza del estado temporal del episodio. Las subclases DEBEN
        llamar a super().end_episode() si añaden estado propio."""
        # el frame actual no arrastra estado de seguimiento en la base
        pass

    # ------------------------------------------------------------------
    def query_language(self, words, detections):
        """Resuelve una consulta con las asignaciones del último frame.

        Las detecciones abstendidas tienen asignación None: el canal de
        instancia no puede puntuarlas (un nombre solo apunta a identidades
        confirmadas); el canal de propiedad (apariencia) sí, porque el
        color es observable sin identidad.
        """
        if not self.uses_language or self._last_feats is None:
            return None
        assignments = self._last_assignments
        feats = self._last_feats
        if len(feats) != len(detections):
            return None
        idx, info = self.language.resolve(words, detections, feats, assignments)
        self._last_query_info = info
        return idx

    # ------------------------------------------------------------------
    def _feed_language(self, frame: dict, feats: list[np.ndarray],
                       decisions: list[Decision]) -> None:
        """Alimenta el módulo lingüístico SOLO con referentes confirmados.

        CORRECCIÓN v2: en la v1 se pasaba la instancia candidata de las
        abstenciones como si fuese una asignación confirmada, de modo que
        ``_feed_language`` confirmaba asociaciones semánticas derivadas de
        abstenciones. Ahora las abstenciones aportan asignación None y el
        canal de instancia las ignora (ver lab/language.py).
        """
        if not self.uses_language:
            return
        assignments = [d.instance if d.committed else None
                       for d in decisions]
        self._last_assignments = assignments
        self._last_feats = feats
        for aud in frame.get("audibles", []):
            self.language.feed_utterance(aud["words"], aud["src_rel"],
                                         frame["detections"], feats,
                                         assignments)

    # ------------------------------------------------------------------
    def _log(self, feats, decisions) -> None:
        for d in decisions:
            self.assignments.append(
                (self.frame_idx, d.det_idx, d.instance, d.hypothesis,
                 d.action))
        self.n_decisions += len(decisions)
        self.n_abstentions += sum(1 for d in decisions
                                  if d.action == "ABSTAIN")

    # ------------------------------------------------------------------
    def stats(self) -> dict:
        store = getattr(self, "store", None)
        n_inst = store.counter if store is not None \
            else getattr(self, "counter", 0)
        out = {
            "n_instances": n_inst,
            "params_bytes": int(self.params_bytes()),
            "n_decisions": self.n_decisions,
        }
        if hasattr(self, "hypothesis_events"):
            out["hypothesis_stats"] = hypothesis_summary(
                self.hypothesis_events)
        return out

    def params_bytes(self) -> int:
        return 0

    def cpu_ms_per_decision(self) -> float:
        if self.n_decisions == 0:
            return 0.0
        return self.cpu_ns / 1e6 / self.n_decisions


# ---------------------------------------------------------------------------
def hypothesis_summary(events: list[dict]) -> dict:
    """Agrega el ciclo de vida de las hipótesis provisionales."""
    if not events:
        return {"n_events": 0}
    from collections import Counter
    c = Counter(e["event"] for e in events)
    resolved = [e for e in events if e["event"] == "resolved"]
    return {
        "n_events": len(events),
        "n_opened": c.get("opened", 0),
        "n_resolved": c.get("resolved", 0),
        "n_revised": c.get("revised", 0),
        "n_dropped": c.get("dropped", 0),
        "mean_frames_to_resolve":
            float(np.mean([e["frames_waited"] for e in resolved]))
            if resolved else None,
    }
