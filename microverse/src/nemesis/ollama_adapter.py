"""Adaptador OPCIONAL para un modelo lingüístico local compartido (Ollama).

NO es un requisito de ejecución: el MICROVERSE funciona íntegramente sin
Ollama. Este adaptador demuestra la extensibilidad de la interfaz
`DecisionEngine`: si existe un Ollama local (http://localhost:11434), se
puede usar como un motor de decisión compartido entre agentes, con
degradación controlada (fallback al motor tabular) si no está disponible.

No descarga modelos ni dependencias automáticamente.
"""
from __future__ import annotations

import json
import random
import urllib.error
import urllib.request
from typing import Tuple

from .cognitive import DecisionEngine
from .perception import Observation


class OllamaEngine(DecisionEngine):
    """Motor de decisión basado en un LLM local compartido vía Ollama.

    Cada llamada traduce la observación parcial y el estado interno a un
    mensaje corto, pide una acción del repertorio y degrada a una política
    aleatoria si el servicio no responde. El historial de consultas se
    registra para auditar el coste (número de invocaciones).
    """

    name = "ollama"

    def __init__(self, memory, learning_cfg=None, agent_id: str = "",
                 model: str = "llama3.2:1b", endpoint: str = "http://localhost:11434",
                 fallback_epsilon: float = 0.2):
        from .cognitive import TabularMind
        self.agent_id = agent_id
        self.model = model
        self.endpoint = endpoint.rstrip("/")
        self.fallback = TabularMind(memory, learning_cfg, agent_id)
        self.fallback_rng = random.Random(hash(agent_id) & 0xFFFFFFFF)
        self.calls = 0
        self.failures = 0
        self._available: bool | None = None

    def is_available(self) -> bool:
        """Comprueba una sola vez si el servicio responde (sin descargar nada)."""
        if self._available is None:
            try:
                with urllib.request.urlopen(f"{self.endpoint}/api/tags",
                                            timeout=1.5) as resp:
                    self._available = resp.status == 200
            except (urllib.error.URLError, OSError, TimeoutError):
                self._available = False
        return self._available

    def decide(self, obs: Observation, internal, hint: str,
               rng: random.Random) -> Tuple[str, str]:
        if not self.is_available():
            self.failures += 1
            return self.fallback.decide(obs, internal, hint, rng)
        from .cognitive import ACTIONS, state_key_from
        state = state_key_from(obs, internal, hint)
        prompt = {
            "role": "Eres la mente de un agente en un mundo 2D. Elige UNA acción.",
            "observacion": {
                "posicion": [obs.x, obs.y],
                "objetos_visibles": [
                    {"tipo": info["obj"], "donde": [pos[0] - obs.x, pos[1] - obs.y]}
                    for pos, info in obs.cells.items() if info.get("obj")],
                "otros_agentes": obs.others,
            },
            "estado_interno": {"energia": round(internal.energy, 2),
                               "curiosidad": round(internal.curiosity, 2),
                               "frustracion": round(internal.frustration, 2)},
            "pista_de_memoria": hint,
            "acciones_posibles": list(ACTIONS),
            "formato_respuesta": "solo el nombre de la acción",
        }
        try:
            payload = json.dumps({"model": self.model, "prompt": json.dumps(
                prompt, ensure_ascii=False), "stream": False}).encode()
            req = urllib.request.Request(f"{self.endpoint}/api/generate",
                                         data=payload,
                                         headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=8) as resp:
                data = json.loads(resp.read().decode())
            self.calls += 1
            answer = str(data.get("response", "")).strip().lower()
            for a in ACTIONS:
                if a in answer:
                    return a, state
            # Respuesta no interpretable: exploración.
            return rng.choice(ACTIONS), state
        except (urllib.error.URLError, OSError, TimeoutError, ValueError):
            self.failures += 1
            return rng.choice(ACTIONS), state

    def learn(self, s: str, a: str, r: float, s2: str) -> None:
        # El aprendizaje continúa en el motor tabular subyacente (memoria
        # procedimental persistente); el LLM es un lector, no un escritor.
        self.fallback.learn(s, a, r, s2)

    def stats(self) -> dict:
        return {"calls": self.calls, "failures": self.failures,
                "available": self.is_available(), "model": self.model}
