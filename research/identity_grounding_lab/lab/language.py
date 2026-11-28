"""Language grounding module.

Learns word meaning from co-occurrence between heard words and gaze-salient
visible entities. Two acquisition channels, both unsupervised:

* property channel: word -> discretised appearance bin (colour bin x pattern
  bin). The binning is a *programmed prior* (feature discretisation); the
  word-to-bin mapping is *acquired*.
* instance channel: word -> the agent's own instance-memory identity. This is
  how proper names bind to persistent individuals. It inherits every error
  the identity system makes — that coupling is exactly what S6 measures.

CORRECCIÓN v2 (semántica de ABSTAIN): el canal de instancia solo aprende
cuando el referente tiene una identidad CONFIRMADA (asignación no None).
Una detección abstendida sigue enseñando palabras de propiedad (el color
es observable sin identidad) pero NUNCA crea ni refuerza una asociación
nombre->instancia: las abstenciones no confirman asociaciones semánticas.
El rechazo se contabiliza (n_skipped_unconfirmed) para auditoría.

The speaker is localised by sound (src_rel), the referent is attended by a
gaze-cone weighting over the other visible detections. Both are observable
magnitudes; no semantics are ever given.
"""

from __future__ import annotations

import math
from collections import defaultdict

import numpy as np

from .features import color_bin, pattern_bin


class WordGrounding:
    NAME_LIKE_MASS = 0.80   # top-1 instance concentration that marks a name
    MIN_INST_MASS = 2.0
    ABSTAIN_PROB = 0.15     # mean word prob below this -> abstain
    ABSTAIN_MARGIN = math.log(1.5)

    def __init__(self):
        self.counts_prop: dict[str, dict[tuple, float]] = defaultdict(
            lambda: defaultdict(float))
        self.counts_inst: dict[str, dict[int, float]] = defaultdict(
            lambda: defaultdict(float))
        self.mass_prop: dict[str, float] = defaultdict(float)
        self.mass_inst: dict[str, float] = defaultdict(float)
        # auditoría v2: exposición total vs alimentada con identidad confirmada
        self.n_utterances = 0
        self.n_referent_localized = 0
        self.n_fed_instance_channel = 0
        self.n_skipped_unconfirmed = 0

    # ------------------------------------------------------------------
    def feed_utterance(self, words: list[str], src_rel: np.ndarray,
                       detections: list[dict], feats: list[np.ndarray],
                       assignments: list) -> None:
        """assignments[j] es la identidad confirmada o None (abstención)."""
        if not words or not detections:
            return
        self.n_utterances += 1
        # localise the speaker by sound
        rels = np.array([d["rel"] for d in detections])
        d2 = np.sum((rels - np.asarray(src_rel)) ** 2, axis=1)
        sp = int(np.argmin(d2))
        if math.sqrt(d2[sp]) > 1.2:
            return  # source unlocalisable
        facing = np.asarray(detections[sp]["facing"])
        fn = np.linalg.norm(facing)
        if fn < 0.5:
            facing = None
        else:
            facing = facing / fn
        best_c, best_j = 0.5, None
        for j, d in enumerate(detections):
            if j == sp:
                continue        # the speaker is not its own referent here
            rel = np.asarray(d["rel"]) - rels[sp]
            n = float(np.linalg.norm(rel))
            if n > 6.0 or n < 1e-6 or facing is None:
                continue
            c = float(np.dot(facing, rel / n))
            if c > best_c:
                best_c, best_j = c, j
        if best_j is not None and best_c > 0.5:
            # winner-take-all joint attention: the referent is the entity the
            # speaker faces (programmed prior over observable geometry; the
            # word-to-referent mapping itself is what gets learned)
            self.n_referent_localized += 1
            j = best_j
            confirmed = assignments[j] is not None
            bk = (color_bin(feats[j]), pattern_bin(feats[j]))
            for w in words:
                # canal de propiedad: observable sin identidad -> siempre
                self.counts_prop[w][bk] += 1.0
                self.mass_prop[w] += 1.0
                # canal de instancia: SOLO identidades confirmadas (v2)
                if confirmed:
                    self.counts_inst[w][assignments[j]] += 1.0
                    self.mass_inst[w] += 1.0
            if confirmed:
                self.n_fed_instance_channel += 1
            else:
                self.n_skipped_unconfirmed += 1

    # ------------------------------------------------------------------
    def _is_name_like(self, w: str) -> bool:
        m = self.mass_inst.get(w, 0.0)
        if m < self.MIN_INST_MASS:
            return False
        top = max(self.counts_inst[w].values())
        return top / m >= self.NAME_LIKE_MASS

    def _word_logprob(self, w: str, bin_key: tuple, instance) -> float:
        """Log-probability that word w was uttered about a detection with
        this bin / this instance identity. A word classified as name-like is
        resolved through the instance channel only (its meaning IS the
        individual); a property word through the appearance-bin channel.
        Each channel is additively smoothed.

        instance None (detección abstendida): el canal de instancia cae al
        suelo de suavizado — un nombre nunca puede resolverse hacia una
        identidad no confirmada."""
        if self._is_name_like(w):
            tot = self.mass_inst[w]
            if instance is None:
                return math.log(0.5 / (tot + 1.0))
            if tot > 0:
                return math.log((self.counts_inst[w].get(instance, 0.0) + 0.5)
                                / (tot + 1.0))
            return math.log(0.5)
        mp = self.mass_prop.get(w, 0.0)
        if mp > 0:
            return math.log((self.counts_prop[w].get(bin_key, 0.0) + 0.5)
                            / (mp + 1.0))
        return math.log(0.5)

    def resolve(self, words: list[str], detections: list[dict],
                feats: list[np.ndarray], assignments: list):
        """Return (index into detections, None if abstain, info dict).

        assignments[j] puede ser None (detección abstendida): el canal de
        instancia no la puntúa, el de propiedad sí.
        """
        if not detections or not words:
            return None, {"reason": "empty"}
        scores = np.zeros(len(detections))
        for j in range(len(detections)):
            bk = (color_bin(feats[j]), pattern_bin(feats[j]))
            s = 0.0
            for w in words:
                s += self._word_logprob(w, bk, assignments[j])
            scores[j] = s
        order = np.argsort(-scores)
        best = int(order[0])
        mean_lp = scores[best] / len(words)
        if math.exp(mean_lp) < self.ABSTAIN_PROB:
            return None, {"reason": "low_prob", "p": math.exp(mean_lp),
                          "order": [int(x) for x in order]}
        if len(order) > 1 and scores[best] - scores[int(order[1])] < self.ABSTAIN_MARGIN:
            return None, {"reason": "ambiguous", "margin":
                          float(scores[best] - scores[int(order[1])]),
                          "order": [int(x) for x in order]}
        return best, {"p": math.exp(mean_lp),
                      "order": [int(x) for x in order]}
