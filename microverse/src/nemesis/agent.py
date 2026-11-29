"""Agente de NEMESIS MICROVERSE.

Cada mente posee:
- Identidad individual (NEMESIS-A01 / NEMESIS-A02).
- Estado interno simulado (curiosidad, frustración, satisfacción, energía y,
  por cada otra mente: confianza, familiaridad, afinidad).
- Memoria propia (aislada de las demás mentes).
- Percepción parcial con mapa cognitivo propio (conocido vs. desconocido).
- Objetivos implícitos (mantener energía, explorar, socializar).
- Historial de experiencias y estado de aprendizaje.
- Capacidad de emitir y recibir mensajes (juego de señales).

Las variables afectivas son instrumentales y transparentes: modulan la
exploración y las interacciones sociales. NO constituyen evidencia de
sentimientos subjetivos reales.
"""
from __future__ import annotations

import random
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Tuple

from . import language as lang
from .cognitive import (ACTIONS, IMPORTANCE, DecisionEngine, clamp01,
                        make_engine)
from .memory import MemoryStore
from .perception import Observation, observe, zone_of
from .world import World


@dataclass
class InternalState:
    """Estado interno simulado del agente (variables instrumentales)."""
    curiosity: float = 0.5
    frustration: float = 0.1
    satisfaction: float = 0.3
    energy: float = 1.0
    # Otra mente -> {trust, familiarity, affinity}
    relations: Dict[str, Dict[str, float]] = field(default_factory=dict)

    def relation(self, other_id: str) -> Dict[str, float]:
        if other_id not in self.relations:
            self.relations[other_id] = {"trust": 0.3, "familiarity": 0.1,
                                        "affinity": 0.2}
        return self.relations[other_id]

    def clamp(self) -> None:
        self.curiosity = clamp01(self.curiosity)
        self.frustration = clamp01(self.frustration)
        self.satisfaction = clamp01(self.satisfaction)
        self.energy = clamp01(self.energy)
        for rel in self.relations.values():
            for k in rel:
                rel[k] = clamp01(rel[k])


class Agent:
    """Una mente independiente del MICROVERSE."""

    def __init__(self, cfg: dict, db_path: str, seed: int):
        self.cfg = dict(cfg)
        self.id: str = cfg["id"]
        self.engine_name = cfg.get("engine", "tabular_q")
        self.memory = MemoryStore(db_path, self.id, cfg.get("memory", {}))
        self.engine: DecisionEngine = make_engine(
            self.engine_name, self.memory, cfg.get("learning", {}), self.id)
        p_cfg = cfg.get("perception", {})
        self.perception_radius = int(p_cfg.get("radius", 2))
        self.perception_noise = float(p_cfg.get("noise", 0.0))

        self.rng = random.Random(seed)
        self.internal = InternalState()
        self.affect_cfg = cfg.get("affect", {})

        # Mapa cognitivo: pos -> {"cell":..., "obj":..., "tick":...}
        self.cognitive_map: Dict[Tuple[int, int], dict] = {}
        self.last_seen: Dict[Tuple[str, Tuple[int, int]], int] = {}
        self.pending: Optional[List] = None   # [estado, acción, recompensa]
        self.last_pick: Optional[Tuple[str, str]] = None  # (tipo, zona)
        self.last_seen_resource: Optional[Tuple[str, str]] = None
        self._last_starving_tick = -100
        self._last_speak_tick = -100
        self.experience_count = 0

        # Políticas de comunicación (juego de señales).
        lcfg = cfg.get("language_policy", {})
        send_mode = lcfg.get("sender", cfg.get("language_policy_mode", "factored"))
        recv_mode = lcfg.get("receiver", cfg.get("language_policy_mode", "factored"))
        self.lang_send = lang.make_policy(send_mode, seed + 1, role="sender")
        self.lang_recv = lang.make_policy(recv_mode, seed + 2, role="receiver")

    # ------------------------------------------------------------------ #
    # Percepción y mapa cognitivo
    # ------------------------------------------------------------------ #
    def perceive(self, world: World) -> Tuple[Observation, int]:
        obs = observe(world, self.id, self.perception_radius,
                      self.perception_noise, self.rng)
        new_cells = 0
        for pos, info in obs.cells.items():
            prev = self.cognitive_map.get(pos)
            if prev is None:
                new_cells += 1
            elif prev["cell"] != info["cell"] and info["cell"] == "floor":
                # Contradicción cartográfica: lo que era muro ahora es suelo
                # (desbloqueo de región percibido por la propia mente).
                from .world import Event
                ev = Event(seq=-1, tick=world.tick, type="MAP_CONTRADICTION",
                           data={"x": pos[0], "y": pos[1],
                                 "was": prev["cell"], "now": info["cell"]})
                self._remember(ev, IMPORTANCE["MAP_CONTRADICTION"])
            self.cognitive_map[pos] = {"cell": info["cell"], "obj": info["obj"],
                                       "tick": world.tick, "available": info["available"]}

        # Curiosidad: novedad perceptiva.
        self.internal.curiosity = clamp01(
            self.internal.curiosity + 0.03 * min(new_cells, 3) - 0.015)

        # Descubrimiento de recursos (con deduplicación temporal).
        for pos, info in obs.cells.items():
            otype = info.get("obj")
            if otype is None or not info.get("available", False):
                continue
            key = (otype, pos)
            if world.tick - self.last_seen.get(key, -1000) >= 25:
                self.last_seen[key] = world.tick
                from .world import Event
                ev = Event(seq=-1, tick=world.tick, type="SEEN_RESOURCE",
                           data={"obj_type": otype, "x": pos[0], "y": pos[1],
                                 "value": info.get("value", 0.0)})
                self._remember(ev, IMPORTANCE["SEEN_RESOURCE"])
                if self.last_seen_resource is None:
                    self.last_seen_resource = (otype, zone_of(pos[1], world.size))
        return obs, new_cells

    def _remember(self, event, importance: float) -> None:
        threshold = float(self.memory.cfg.get("min_importance", 0.3))
        if importance >= threshold:
            self.memory.write_episodic(event, importance)

    # ------------------------------------------------------------------ #
    # Decisión
    # ------------------------------------------------------------------ #
    def memory_direction_hint(self, tick: int) -> str:
        """Uso dirigido a metas de la memoria: dirección al recurso recordado.

        Combina hechos semánticos (fuentes conocidas) y, en su defecto,
        episodios de recolección recientes. Si no hay memoria, devuelve 'none'.
        """
        pos = self._current_pos
        best = None      # (distancia, x, y)
        if self.memory.enabled and self.memory.semantic_enabled:
            for fact in self.memory.semantic_facts(prefix="source:"):
                v = fact["value"]
                if v.get("kind") != "source":
                    continue
                try:
                    loc = v.get("location", "")
                    fx, fy = (int(p) for p in loc.split(","))
                except (ValueError, AttributeError):
                    continue
                d = abs(fx - pos[0]) + abs(fy - pos[1])
                # Pondera por confianza: los hechos dudosos pesan menos.
                d_eff = d - 3.0 * fact["confidence"]
                if best is None or d_eff < best[0]:
                    best = (d_eff, fx, fy)
        if best is None and self.memory.enabled and self.memory.episodic_enabled:
            recs = self.memory.recall_relevant(tick, event_type="PICKED", k=8)
            for rec in recs:
                try:
                    loc = rec.get("location", "")
                    if not loc:
                        continue
                    fx, fy = (int(p) for p in loc.split(","))
                except ValueError:
                    continue
                d = abs(fx - pos[0]) + abs(fy - pos[1])
                if best is None or d < best[0]:
                    best = (d, fx, fy)
        if best is None:
            return "none"
        _d, fx, fy = best
        if (fx, fy) == tuple(pos):
            return "on"
        dx, dy = fx - pos[0], fy - pos[1]
        if abs(dx) >= abs(dy):
            return "e" if dx > 0 else "w"
        return "s" if dy > 0 else "n"

    def decide(self, obs: Observation, world_tick: int) -> str:
        self._current_pos = (obs.x, obs.y)
        hint = self.memory_direction_hint(world_tick)
        action, s = self.engine.decide(obs, self.internal, hint, self.rng)
        if self.pending is not None:
            # Aprendizaje de la transición anterior con el nuevo estado.
            self.engine.learn(self.pending[0], self.pending[1], self.pending[2], s)
        self.pending = [s, action, 0.0]
        return action

    def add_reward(self, r: float) -> None:
        """Recompensa adicional (p. ej. resultado del juego de señales)."""
        if self.pending is not None:
            self.pending[2] += r

    # ------------------------------------------------------------------ #
    # Retroalimentación y dinámica afectiva
    # ------------------------------------------------------------------ #
    def apply_feedback(self, action: str, reward: float, info: dict, events,
                       new_cells: int, world_tick: int) -> None:
        intrinsic = 0.01 * min(new_cells, 5)   # recompensa intrínseca de novedad
        if self.pending is not None:
            self.pending[2] += reward + intrinsic

        decay = float(self.affect_cfg.get("energy_decay", 0.0045))
        if action == "rest":
            decay *= 0.25
        self.internal.energy = clamp01(self.internal.energy - decay)
        if "energy_gain" in info:
            self.internal.energy = clamp01(self.internal.energy + info["energy_gain"])

        e = self.internal
        if reward >= 0.5:
            e.satisfaction = clamp01(e.satisfaction + 0.25)
            e.frustration = clamp01(e.frustration - 0.15)
        elif reward <= -0.05:
            e.frustration = clamp01(e.frustration + 0.12)
            e.satisfaction = clamp01(e.satisfaction - 0.05)
        e.satisfaction = clamp01(e.satisfaction - 0.03)
        e.frustration = clamp01(e.frustration - 0.03)
        e.curiosity = clamp01(e.curiosity - 0.002)

        if e.energy <= 0.05 and world_tick - self._last_starving_tick > 20:
            self._last_starving_tick = world_tick
            from .world import Event
            ev = Event(seq=-1, tick=world_tick, type="STARVING",
                       data={"x": self._current_pos[0], "y": self._current_pos[1]})
            self._remember(ev, IMPORTANCE["STARVING"])
            if self.pending is not None:
                self.pending[2] -= 0.3

        for ev in events:
            self._remember(ev, IMPORTANCE.get(ev.type, 0.2))

        if info.get("picked"):
            obj_type = info["obj_type"]
            zone = zone_of(self._current_pos[1], info.get("world_size", 12))
            self.last_pick = (obj_type, zone)
            if self.memory.enabled and self.memory.semantic_enabled:
                self.memory.learn_semantic(
                    f"source:{obj_type}@{self._current_pos[0]},{self._current_pos[1]}",
                    {"kind": "source", "obj_type": obj_type,
                     "location": f"{self._current_pos[0]},{self._current_pos[1]}"},
                    0.6, "experience")
        self.experience_count += 1

    def update_relation(self, other_id: str, interaction: str, success: bool,
                        tick: int, deltas: Optional[dict] = None) -> None:
        """Actualiza la relación con otra mente y la registra en memoria social."""
        rel = self.internal.relation(other_id)
        default = {
            "message": {"trust": 0.04 if success else -0.03,
                        "affinity": 0.02 if success else -0.01},
            "share": {"trust": 0.08, "affinity": 0.05, "familiarity": 0.05},
            "meet": {"familiarity": 0.01},
            "teach": {"trust": 0.04, "affinity": 0.02},
        }
        d = dict(deltas or default.get(interaction, {}))
        for k, v in d.items():
            rel[k] = clamp01(rel.get(k, 0.0) + v)
        # Decaimiento lento de familiaridad.
        rel["familiarity"] = clamp01(rel.get("familiarity", 0.0) - 0.002)
        self.memory.record_social(other_id, interaction,
                                  "ok" if success else "fail", tick)

    # ------------------------------------------------------------------ #
    # Serialización (snapshots, persistencia, herencia)
    # ------------------------------------------------------------------ #
    def serialize_state(self) -> dict:
        return {
            "internal": {
                "curiosity": self.internal.curiosity,
                "frustration": self.internal.frustration,
                "satisfaction": self.internal.satisfaction,
                "energy": self.internal.energy,
                "relations": {k: dict(v) for k, v in self.internal.relations.items()},
            },
            "cognitive_map_size": len(self.cognitive_map),
            "experience_count": self.experience_count,
            "engine": self.engine.name,
            "last_pick": self.last_pick,
        }

    def load_internal_state(self, state: dict) -> None:
        internal = state.get("internal", state)
        self.internal.curiosity = float(internal.get("curiosity", 0.5))
        self.internal.frustration = float(internal.get("frustration", 0.1))
        self.internal.satisfaction = float(internal.get("satisfaction", 0.3))
        self.internal.energy = float(internal.get("energy", 1.0))
        for other, rel in internal.get("relations", {}).items():
            self.internal.relations[other] = {k: float(v) for k, v in rel.items()}

    def save_policies(self) -> None:
        if not self.memory.enabled:
            return
        self.memory.save_policy("lang_send", self.lang_send.to_dict())
        self.memory.save_policy("lang_recv", self.lang_recv.to_dict())

    def load_policies(self) -> bool:
        send = self.memory.load_policy("lang_send")
        recv = self.memory.load_policy("lang_recv")
        if send:
            self.lang_send = lang.policy_from_dict(send)
        if recv:
            self.lang_recv = lang.policy_from_dict(recv)
        return bool(send and recv)

    def close(self) -> None:
        self.save_policies()
        self.memory.close()
