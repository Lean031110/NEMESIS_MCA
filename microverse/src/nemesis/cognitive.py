"""Arquitectura cognitiva de NEMESIS MICROVERSE.

Define la interfaz `DecisionEngine`, que permite incorporar distintos motores
de decisión (tabular, adaptativo, o en el futuro un LLM local compartido a
través del adaptador opcional de Ollama). La v0.1.0 implementa:

- `TabularMind`: aprendizaje por refuerzo tabular (Q-learning con
  exploración epsilon-greedy modulada por los estados internos simulados).

La abstracción del estado es deliberadamente compacta (características
legibles y auditable) para que el aprendizaje sea posible con miles de
iteraciones en CPU y sin modelos grandes.
"""
from __future__ import annotations

import random
from abc import ABC, abstractmethod
from typing import Optional, Tuple

from .memory import MemoryStore
from .perception import Observation, salience_ranking, direction_to

ACTIONS = ("move_n", "move_s", "move_e", "move_w", "pick", "rest", "share", "speak")

MOVE_DELTAS = {
    "move_n": (0, -1), "move_s": (0, 1),
    "move_e": (1, 0), "move_w": (-1, 0),
}

# Importancia por defecto de cada tipo de acontecimiento para la memoria
# episódica (solo se archivan los que alcanzan el umbral de la configuración).
IMPORTANCE = {
    "PICKED": 0.8, "PICK_FAILED": 0.2, "BLOCKED": 0.15, "MOVED": 0.05,
    "REST": 0.05, "SHARED": 0.7, "SHARE_FAILED": 0.2, "SPOKE": 0.3,
    "MESSAGE_OK": 0.6, "MESSAGE_FAIL": 0.4, "REGION_UNLOCKED": 0.95,
    "SEEN_RESOURCE": 0.45, "MAP_CONTRADICTION": 0.5, "STARVING": 0.5,
    "REGREW": 0.1, "SPAWN": 0.9, "KNOWLEDGE_TRANSFER": 0.75,
}


def clamp01(v: float) -> float:
    return max(0.0, min(1.0, v))


def state_key_from(obs: Observation, internal, hint: str) -> str:
    """Abstracción del estado para el aprendizaje tabular.

    La atención prioriza la percepción presente: si hay un recurso visible,
    la clave no incluye la pista de memoria (evita fragmentar el espacio de
    estados y degradar el aprendizaje motor). La memoria solo entra en juego
    cuando no se ve nada, guiando hacia recursos recordados.

    => res_dir (6) x energía (3) x frustración (2) + (none x pista 6):
    66 estados efectivos frente a 216 de la variante sin priorizar.
    """
    top = salience_ranking(obs, k=1)
    if top:
        (tx, ty), _info, _score = top[0]
        res_dir = direction_to(obs.x, obs.y, tx, ty)
    else:
        res_dir = "none"
    energy_bucket = "e0" if internal.energy < 0.33 else ("e1" if internal.energy < 0.66 else "e2")
    frustration = "f1" if internal.frustration > 0.5 else "f0"
    if res_dir == "none":
        return f"none|{hint}|{energy_bucket}|{frustration}"
    return f"{res_dir}|-|{energy_bucket}|{frustration}"


class DecisionEngine(ABC):
    """Interfaz de motor de decisión.

    Contrato:
    - `decide` nunca recibe el estado global del mundo, solo la observación
      parcial, el estado interno simulado y la pista de memoria.
    - `learn` recibe exclusivamente la transición (s, a, r, s2).
    """

    name = "abstract"

    @abstractmethod
    def decide(self, obs: Observation, internal, hint: str,
               rng: random.Random) -> Tuple[str, str]:
        """Devuelve (acción, clave_de_estado)."""

    @abstractmethod
    def learn(self, s: str, a: str, r: float, s2: str) -> None:
        """Actualiza la política a partir de la experiencia."""


class TabularMind(DecisionEngine):
    """Q-learning tabular con epsilon modulado por estados internos.

    La curiosidad aumenta la exploración; la frustración lleva a probar
    alternativas. La tabla Q es la memoria procedimental del agente.
    """

    name = "tabular_q"

    def __init__(self, memory: MemoryStore, learning_cfg: Optional[dict] = None,
                 agent_id: str = ""):
        cfg = dict(learning_cfg or {})
        self.agent_id = agent_id
        self.memory = memory
        self.alpha = float(cfg.get("alpha", 0.25))
        self.gamma = float(cfg.get("gamma", 0.9))
        self.epsilon = float(cfg.get("epsilon", 0.18))

    def _epsilon_effective(self, internal) -> float:
        eps = self.epsilon * (0.5 + internal.curiosity) + 0.12 * internal.frustration
        return max(0.02, min(0.5, eps))

    def decide(self, obs: Observation, internal, hint: str,
               rng: random.Random) -> Tuple[str, str]:
        s = state_key_from(obs, internal, hint)
        if rng.random() < self._epsilon_effective(internal):
            action = rng.choice(ACTIONS)
        else:
            best_q = None
            best_actions = []
            for a in ACTIONS:
                q, _visits = self.memory.q_get(s, a)
                if best_q is None or q > best_q + 1e-12:
                    best_q = q
                    best_actions = [a]
                elif abs(q - best_q) <= 1e-12:
                    best_actions.append(a)
            action = rng.choice(best_actions) if best_actions else rng.choice(ACTIONS)
        return action, s

    def learn(self, s: str, a: str, r: float, s2: str) -> None:
        q_old, visits = self.memory.q_get(s, a)
        max_next = max(self.memory.q_get(s2, a2)[0] for a2 in ACTIONS)
        q_new = q_old + self.alpha * (r + self.gamma * max_next - q_old)
        self.memory.q_set(s, a, q_new, visits + 1)


def make_engine(engine_name: str, memory: MemoryStore, learning_cfg: dict,
                agent_id: str) -> DecisionEngine:
    """Registro de motores de decisión (extensible en el futuro)."""
    if engine_name in ("", "tabular_q", "tabular"):
        return TabularMind(memory, learning_cfg, agent_id)
    raise ValueError(f"Motor de decisión desconocido: {engine_name!r}"
                     " (disponibles: tabular_q)")
