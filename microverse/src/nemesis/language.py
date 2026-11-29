"""Juego de señales: experimento de lenguaje emergente.

Diseño (juego de señalización al estilo Lewis, sin significados asignados):

- Un vocabulario de 8 símbolos arbitrarios (s0..s7) SIN significado previo.
- El hablante conoce un contexto (par tipo-de-recurso x zona) que el oyente
  desconoce; emite un símbolo.
- El oyente recibe SOLO el símbolo y realiza una selección entre los
  contextos posibles.
- Ambos reciben exclusivamente la señal binaria de éxito/fracaso (la
  respuesta correcta la conoce el evaluador, nunca las mentes).
- Las estrategias de asociación se modifican por refuerzo a partir de la
  experiencia.

Políticas:
- `direct`: tablas contexto->símbolo y símbolo->elección (sin generalización).
- `factored`: tablas factorizadas por tipo y por zona, que permiten
  generalizar a combinaciones no vistas durante el aprendizaje.

El sistema de evaluación (éxito) es externo a las mentes: no hay canal por
el que el agente pueda recibir la respuesta correcta más que la señal de
éxito. Los significados NO están codificados en los agentes: solo la
interacción decide qué símbolos resultan útiles.
"""
from __future__ import annotations

import math
import random
from abc import ABC, abstractmethod
from typing import Dict, List, Optional, Tuple

CONTEXT_TYPES = ("food", "water", "mineral")
CONTEXT_ZONES = ("north", "center", "south")
CONTEXTS: List[Tuple[str, str]] = [(t, z) for t in CONTEXT_TYPES for z in CONTEXT_ZONES]
VOCAB_SIZE = 8
SYMBOLS = [f"s{i}" for i in range(VOCAB_SIZE)]


# --------------------------------------------------------------------- #
# Políticas de comunicación
# --------------------------------------------------------------------- #
class SendPolicy(ABC):
    @abstractmethod
    def score(self, context: Tuple[str, str], symbol: str) -> float: ...
    @abstractmethod
    def update(self, context: Tuple[str, str], symbol: str, success: bool,
               alpha: float) -> None: ...
    @abstractmethod
    def to_dict(self) -> dict: ...


class RecvPolicy(ABC):
    @abstractmethod
    def score(self, symbol: str, choice: Tuple[str, str]) -> float: ...
    @abstractmethod
    def update(self, symbol: str, choice: Tuple[str, str], success: bool,
               alpha: float) -> None: ...
    @abstractmethod
    def to_dict(self) -> dict: ...


class DirectSend(SendPolicy):
    """Tabla directa contexto->símbolo. No generaliza a contextos nuevos."""

    def __init__(self, rng: Optional[random.Random] = None):
        self.w: Dict[Tuple[str, str], Dict[str, float]] = {
            c: {s: 0.0 for s in SYMBOLS} for c in CONTEXTS}

    def score(self, context, symbol):
        return self.w[context][symbol]

    def update(self, context, symbol, success, alpha):
        self.w[context][symbol] += alpha if success else -alpha

    def to_dict(self):
        return {"kind": "direct_send",
                "w": {f"{c[0]}|{c[1]}": dict(v) for c, v in self.w.items()}}


class DirectRecv(RecvPolicy):
    def __init__(self, rng: Optional[random.Random] = None):
        self.w: Dict[str, Dict[Tuple[str, str], float]] = {
            s: {c: 0.0 for c in CONTEXTS} for s in SYMBOLS}

    def score(self, symbol, choice):
        return self.w[symbol][choice]

    def update(self, symbol, choice, success, alpha):
        self.w[symbol][choice] += alpha if success else -alpha

    def to_dict(self):
        return {"kind": "direct_recv",
                "w": {s: {f"{c[0]}|{c[1]}": v for c, v in ch.items()}
                      for s, ch in self.w.items()}}


class FactoredSend(SendPolicy):
    """Puntaje factorizado: w_tipo[tipo][símbolo] + w_zona[zona][símbolo].

    Un contexto no visto puede heredar las asociaciones aprendidas de sus
    componentes: eso permite generalizar más allá del entrenamiento.
    """

    def __init__(self, rng: Optional[random.Random] = None):
        self.w_type: Dict[str, Dict[str, float]] = {
            t: {s: 0.0 for s in SYMBOLS} for t in CONTEXT_TYPES}
        self.w_zone: Dict[str, Dict[str, float]] = {
            z: {s: 0.0 for s in SYMBOLS} for z in CONTEXT_ZONES}

    def score(self, context, symbol):
        t, z = context
        return self.w_type[t][symbol] + self.w_zone[z][symbol]

    def update(self, context, symbol, success, alpha):
        t, z = context
        # Actualización simétrica: evita que un factor compartido derive
        # por refuerzos asimétricos de contextos distintos (interferencia).
        delta = alpha if success else -alpha
        self.w_type[t][symbol] += delta
        self.w_zone[z][symbol] += delta

    def to_dict(self):
        return {"kind": "factored_send",
                "w_type": {t: dict(v) for t, v in self.w_type.items()},
                "w_zone": {z: dict(v) for z, v in self.w_zone.items()}}


class FactoredRecv(RecvPolicy):
    def __init__(self, rng: Optional[random.Random] = None):
        self.w_type: Dict[str, Dict[str, float]] = {
            s: {t: 0.0 for t in CONTEXT_TYPES} for s in SYMBOLS}
        self.w_zone: Dict[str, Dict[str, float]] = {
            s: {z: 0.0 for z in CONTEXT_ZONES} for s in SYMBOLS}

    def score(self, symbol, choice):
        t, z = choice
        return self.w_type[symbol][t] + self.w_zone[symbol][z]

    def update(self, symbol, choice, success, alpha):
        t, z = choice
        delta = alpha if success else -alpha
        self.w_type[symbol][t] += delta
        self.w_zone[symbol][z] += delta

    def to_dict(self):
        return {"kind": "factored_recv",
                "w_type": {s: dict(v) for s, v in self.w_type.items()},
                "w_zone": {s: dict(v) for s, v in self.w_zone.items()}}


def make_policy(name: str, seed: int = 0, role: str = "sender"):
    rng = random.Random(seed)
    table = {
        "factored": (FactoredSend, FactoredRecv),
        "direct": (DirectSend, DirectRecv),
        "random": None,   # manejado por el juego (elección uniforme)
    }
    if name == "random":
        return RandomPolicy()
    pair = table.get(name)
    if pair is None:
        raise ValueError(f"Política desconocida: {name!r}")
    cls = pair[0] if role == "sender" else pair[1]
    return cls(rng)


class RandomPolicy:
    """Política aleatoria (línea base): elige uniformemente, no aprende."""

    kind = "random"

    def choose_symbol(self, rng, context=None):
        return rng.choice(SYMBOLS)

    def choose_choice(self, rng, symbol=None):
        return rng.choice(CONTEXTS)

    def to_dict(self):
        return {"kind": "random"}


# --------------------------------------------------------------------- #
# Carga de políticas serializadas
# --------------------------------------------------------------------- #
def policy_from_dict(d: dict):
    kind = d.get("kind")
    if kind == "direct_send":
        p = DirectSend()
        for c, v in d["w"].items():
            t, z = c.split("|")
            p.w[(t, z)] = {s: float(x) for s, x in v.items()}
        return p
    if kind == "direct_recv":
        p = DirectRecv()
        for s, ch in d["w"].items():
            p.w[s] = {(c.split("|")[0], c.split("|")[1]): float(x)
                      for c, x in ch.items()}
        return p
    if kind == "factored_send":
        p = FactoredSend()
        p.w_type = {t: {s: float(x) for s, x in v.items()}
                    for t, v in d["w_type"].items()}
        p.w_zone = {z: {s: float(x) for s, x in v.items()}
                    for z, v in d["w_zone"].items()}
        return p
    if kind == "factored_recv":
        p = FactoredRecv()
        p.w_type = {s: {t: float(x) for t, x in v.items()}
                    for s, v in d["w_type"].items()}
        p.w_zone = {s: {z: float(x) for z, x in v.items()}
                    for s, v in d["w_zone"].items()}
        return p
    if kind == "random":
        return RandomPolicy()
    raise ValueError(f"Política serializada desconocida: {kind!r}")


def send_policy_from_dict(d: dict) -> SendPolicy:
    return policy_from_dict(d)


def recv_policy_from_dict(d: dict) -> RecvPolicy:
    return policy_from_dict(d)


# --------------------------------------------------------------------- #
# El juego de señales
# --------------------------------------------------------------------- #
class SignalingGame:
    """Orquesta las rondas de comunicación entre dos mentes.

    El evaluador (esta clase + el simulador) conoce el contexto correcto;
    las mentes solo reciben el símbolo y la señal binaria de éxito.
    """

    def __init__(self, cfg: Optional[dict] = None, rng: Optional[random.Random] = None):
        self.cfg = dict(cfg or {})
        self.rng = rng or random.Random(0)
        self.alpha = float(self.cfg.get("alpha", 0.4))
        self.epsilon_start = float(self.cfg.get("epsilon_start", 0.25))
        self.epsilon_min = float(self.cfg.get("epsilon_min", 0.02))
        self.decay_rounds = float(self.cfg.get("decay_rounds", 2000))
        self.policy_mode = self.cfg.get("policy", "factored")
        self.mode = self.cfg.get("mode", "grounded")     # grounded | controlled
        self.holdout = [tuple(c) for c in self.cfg.get("holdout", [])]
        self.train_contexts = [c for c in CONTEXTS if c not in self.holdout]
        self.round_count = 0
        self.records: List[dict] = []
        # Métricas de ventana.
        self._window: List[bool] = []
        self._holdout_window: List[bool] = []

    # ------------------------------ #
    def epsilon(self) -> float:
        progress = min(1.0, self.round_count / max(1.0, self.decay_rounds))
        return max(self.epsilon_min, self.epsilon_start * (1.0 - progress))

    def _choose_symbol(self, sender_agent, context):
        if isinstance(sender_agent.lang_send, RandomPolicy):
            return sender_agent.lang_send.choose_symbol(self.rng)
        eps = self.epsilon()
        if self.rng.random() < eps:
            return self.rng.choice(SYMBOLS)
        best, best_s, ties = None, None, []
        for s in SYMBOLS:
            v = sender_agent.lang_send.score(context, s)
            if best is None or v > best + 1e-12:
                best, ties = v, [s]
            elif abs(v - best) <= 1e-12:
                ties.append(s)
        return self.rng.choice(ties) if ties else self.rng.choice(SYMBOLS)

    def _choose_choice(self, receiver_agent, symbol):
        if isinstance(receiver_agent.lang_recv, RandomPolicy):
            return receiver_agent.lang_recv.choose_choice(self.rng)
        eps = self.epsilon()
        if self.rng.random() < eps:
            return self.rng.choice(CONTEXTS)
        best, ties = None, []
        for c in CONTEXTS:
            v = receiver_agent.lang_recv.score(symbol, c)
            if best is None or v > best + 1e-12:
                best, ties = v, [c]
            elif abs(v - best) <= 1e-12:
                ties.append(c)
        return self.rng.choice(ties) if ties else self.rng.choice(CONTEXTS)

    # ------------------------------ #
    def round(self, sender_agent, receiver_agent, context: Tuple[str, str],
              tick: int, train: bool = True, mode: Optional[str] = None) -> dict:
        """Una ronda: símbolo -> selección -> señal de éxito para ambos."""
        self.round_count += 1
        symbol = self._choose_symbol(sender_agent, context)
        choice = self._choose_choice(receiver_agent, symbol)
        success = (choice == context)

        if train and not isinstance(sender_agent.lang_send, RandomPolicy):
            sender_agent.lang_send.update(context, symbol, success, self.alpha)
            receiver_agent.lang_recv.update(symbol, choice, success, self.alpha)

        rec = {
            "tick": tick, "round": self.round_count,
            "sender": sender_agent.id, "receiver": receiver_agent.id,
            "symbol": symbol, "context": f"{context[0]}|{context[1]}",
            "choice": f"{choice[0]}|{choice[1]}", "success": success,
            "train": train, "mode": mode or self.mode,
        }
        self.records.append(rec)
        if len(self.records) > 20000:
            self.records = self.records[-10000:]
        if train:
            self._window.append(success)
            if len(self._window) > 400:
                self._window.pop(0)
        else:
            self._holdout_window.append(success)
            if len(self._holdout_window) > 400:
                self._holdout_window.pop(0)
        return rec

    def sample_context(self) -> Tuple[Tuple[str, str], bool]:
        """Modo controlado: 80% contextos de entrenamiento, 20% reservados."""
        if self.holdout and self.rng.random() < 0.2:
            return self.rng.choice(self.holdout), False
        return self.rng.choice(self.train_contexts or CONTEXTS), True

    def ground_context(self, sender_agent) -> Optional[Tuple[str, str]]:
        """Contexto real desde la experiencia del hablante (último recurso
        descubierto o recolectado); None si aún no tiene experiencia."""
        src = sender_agent.last_pick or sender_agent.last_seen_resource
        if src is None:
            return None
        return (src[0], src[1])

    # ------------------------------ #
    # Métricas científicas
    # ------------------------------ #
    def success_rate(self, window: int = 200) -> Optional[float]:
        if not self._window:
            return None
        w = self._window[-window:]
        return sum(w) / len(w)

    def holdout_success_rate(self) -> Optional[float]:
        if not self._holdout_window:
            return None
        return sum(self._holdout_window) / len(self._holdout_window)

    def symbol_stability(self, sender_agent, last_n: int = 300) -> Optional[float]:
        """Fracción de contextos cuyo símbolo argmax es estable entre ventanas.

        Se calcula POR EMISOR (cada hablante tiene su propia política de
        emisión; mezclar emisores inflaría falsamente la inestabilidad).
        """
        if isinstance(sender_agent.lang_send, RandomPolicy):
            return None
        recs = [r for r in self.records[-2 * last_n:]
                if r["train"] and r["sender"] == sender_agent.id]
        if len(recs) < 30:
            return None
        mid = len(recs) // 2
        halves = (recs[:mid], recs[mid:])

        def argmax_map(rs):
            counts: Dict[str, Dict[str, int]] = {}
            for r in rs:
                ctx = r["context"]
                counts.setdefault(ctx, {})
                counts[ctx][r["symbol"]] = counts[ctx].get(r["symbol"], 0) + 1
            return {c: max(v.items(), key=lambda kv: kv[1])[0] for c, v in counts.items()}

        m1, m2 = argmax_map(halves[0]), argmax_map(halves[1])
        common = set(m1) & set(m2)
        if not common:
            return None
        return sum(1 for c in common if m1[c] == m2[c]) / len(common)

    def symbol_ambiguity(self, sender_agent) -> Optional[float]:
        """Ambigüedad: fracción de símbolos que son argmax de >1 contexto."""
        if isinstance(sender_agent.lang_send, RandomPolicy):
            return None
        argmax_sym = {}
        for c in CONTEXTS:
            best, best_s = None, None
            for s in SYMBOLS:
                v = sender_agent.lang_send.score(c, s)
                if best is None or v > best:
                    best, best_s = v, s
            argmax_sym[c] = best_s
        used = list(argmax_sym.values())
        if not used:
            return None
        dup = sum(1 for s in set(used) if used.count(s) > 1)
        return dup / len(set(used))

    def metrics(self, sender_agent) -> dict:
        return {
            "rounds": self.round_count,
            "success_rate": self.success_rate(),
            "holdout_success_rate": self.holdout_success_rate(),
            "symbol_stability": self.symbol_stability(sender_agent),
            "symbol_ambiguity": self.symbol_ambiguity(sender_agent),
            "epsilon": self.epsilon(),
        }

    def reset_partner(self, agent, seed: int = 0) -> None:
        """Sustituye la política de un agente (adaptación a interlocutor nuevo)."""
        mode = self.policy_mode if self.policy_mode != "random" else "factored"
        agent.lang_recv = make_policy(mode, seed, role="receiver")
        self._window.clear()
