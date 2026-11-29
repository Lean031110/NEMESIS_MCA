"""Simulador de NEMESIS MICROVERSE.

Orquesta el mundo, las mentes, el juego de señales, la memoria y las
métricas. Es la interfaz headless de simulación, totalmente independiente
del sistema de visualización (que solo lee estados serializados).

Incluye:
- Bucle determinista por tick (misma semilla => misma trayectoria).
- Registro de métricas por tick y agregadas (con curvas por bloques).
- Expansión del mundo por capacidades demostradas (con verificación de
  conocimientos contra la verdad del mundo).
- Propuestas de cambio de reglas probadas en entorno aislado (sandbox).
- Puntos de control (persistencia) y reanudación tras reinicio.

Seguridad experimental:
- Las mentes solo reciben observaciones parciales; nunca referencias al
  mundo, al simulador ni al evaluador.
- Las recompensas las calcula exclusivamente el simulador.
- El registro de acontecimientos es append-only y lo escribe solo el
  simulador.
- El número de agentes lo fija la configuración; las mentes no pueden
  crear agentes.
"""
from __future__ import annotations

import copy
import json
import os
import random
import time
from collections import deque
from typing import Dict, List, Optional, Tuple

from . import language as lang
from .agent import Agent
from .cognitive import MOVE_DELTAS
from .evolution import transfer_knowledge
from .memory import SimulationLog, db_size_bytes, init_db
from .world import World


class RunMetrics:
    """Métricas conductuales del simulador (independientes de las mentes)."""

    def __init__(self):
        self.pick_ok: Dict[str, int] = {}
        self.pick_fail: Dict[str, int] = {}
        self.action_counts: Dict[str, Dict[str, int]] = {}
        self.energy_series: Dict[str, List[float]] = {}
        self.window: Dict[str, deque] = {}
        self.pick_series: Dict[str, List[Tuple[int, bool]]] = {}
        self.comm_window: deque = deque(maxlen=400)
        self.comm_series: List[Tuple[int, bool]] = []
        self.rewards: Dict[str, float] = {}
        self.start_cpu = time.process_time()

    def record(self, agent_id: str, action: str, reward: float, info: dict,
               energy: float) -> None:
        self.action_counts.setdefault(agent_id, {})
        self.action_counts[agent_id][action] = \
            self.action_counts[agent_id].get(action, 0) + 1
        self.rewards[agent_id] = self.rewards.get(agent_id, 0.0) + reward
        if info.get("picked") is True:
            self.pick_ok[agent_id] = self.pick_ok.get(agent_id, 0) + 1
            self._push_window(agent_id, True)
            self.pick_series.setdefault(agent_id, []).append((self._tick, True))
        elif info.get("picked") is False:
            self.pick_fail[agent_id] = self.pick_fail.get(agent_id, 0) + 1
            self._push_window(agent_id, False)
            self.pick_series.setdefault(agent_id, []).append((self._tick, False))
        self.energy_series.setdefault(agent_id, [])
        if len(self.energy_series[agent_id]) < 20000:
            self.energy_series[agent_id].append(energy)

    def _push_window(self, agent_id: str, ok: bool) -> None:
        self.window.setdefault(agent_id, deque(maxlen=500))
        self.window[agent_id].append(ok)

    def set_tick(self, tick: int) -> None:
        self._tick = tick

    def record_comm(self, success: bool, tick: int = 0) -> None:
        self.comm_window.append(bool(success))
        self.comm_series.append((tick, bool(success)))

    def foraging_success(self, agent_id: str) -> Optional[float]:
        w = self.window.get(agent_id)
        if not w:
            return None
        return sum(w) / len(w)

    def comm_success(self) -> Optional[float]:
        if not self.comm_window:
            return None
        return sum(self.comm_window) / len(self.comm_window)

    def avg_energy(self, agent_id: str, last: int = 200) -> Optional[float]:
        s = self.energy_series.get(agent_id)
        if not s:
            return None
        chunk = s[-last:]
        return sum(chunk) / len(chunk)

    def binned_foraging(self, agent_id: str, bins: int = 3,
                        last_tick: int = 1) -> List[Optional[float]]:
        """Tasa de éxito de recolección por bloques temporales (curva)."""
        series = self.pick_series.get(agent_id, [])
        if not series:
            return [None] * bins
        width = max(1, last_tick // bins)
        out = []
        for b in range(bins):
            lo, hi = b * width, (b + 1) * width
            chunk = [ok for t, ok in series if lo < t <= hi]
            out.append(round(sum(chunk) / len(chunk), 4) if chunk else None)
        return out

    def binned_comm(self, bins: int = 3, last_tick: int = 1) -> List[Optional[float]]:
        if not self.comm_series:
            return [None] * bins
        width = max(1, last_tick // bins)
        out = []
        for b in range(bins):
            lo, hi = b * width, (b + 1) * width
            chunk = [ok for t, ok in self.comm_series if lo < t <= hi]
            out.append(round(sum(chunk) / len(chunk), 4) if chunk else None)
        return out

    def to_dict(self) -> dict:
        return {
            "pick_ok": dict(self.pick_ok),
            "pick_fail": dict(self.pick_fail),
            "foraging_success": {a: self.foraging_success(a) for a in self.action_counts},
            "comm_success": self.comm_success(),
            "avg_energy": {a: self.avg_energy(a) for a in self.action_counts},
            "total_reward": dict(self.rewards),
            "action_counts": self.action_counts,
        }


def deep_merge(base, override):
    """Fusión profunda de configuraciones.

    Listas de diccionarios: se fusionan por 'id' (si existe) o por posición;
    el resto de listas (semillas, spawns, holdout...) se sustituyen enteras.
    """
    if isinstance(base, dict) and isinstance(override, dict):
        out = copy.deepcopy(base)
        for k, v in override.items():
            out[k] = deep_merge(out[k], v) if k in out else copy.deepcopy(v)
        return out
    if isinstance(base, list) and isinstance(override, list):
        if (base and override
                and all(isinstance(x, dict) for x in base)
                and all(isinstance(x, dict) for x in override)
                and len(override) <= len(base)):
            out = copy.deepcopy(base)
            for i, ov in enumerate(override):
                if "id" in ov:
                    for j, bv in enumerate(out):
                        if bv.get("id") == ov["id"]:
                            out[j] = deep_merge(bv, ov)
                            break
                    else:
                        out.append(copy.deepcopy(ov))
                else:
                    out[i] = deep_merge(out[i], ov)
            return out
        return copy.deepcopy(override)
    return copy.deepcopy(override) if isinstance(override, (dict, list)) else override


def apply_patch(config: dict, patch: Dict[str, object]) -> dict:
    """Aplica un parche de configuración con claves de ruta punteada."""
    cfg = copy.deepcopy(config)
    for dotted, value in patch.items():
        keys = dotted.split(".")
        node = cfg
        for k in keys[:-1]:
            node = node.setdefault(k, {})
        node[keys[-1]] = value
    return cfg


class Simulator:
    """Simulación completa del MICROVERSE."""

    def __init__(self, config: dict, db_path: str, seed: int,
                 resume: bool = False):
        self.config = config
        self.db_path = db_path
        self.seed = int(seed)
        init_db(db_path)
        self.log = SimulationLog(db_path)

        wcfg = config.get("world", {})
        self.world = World(size=int(wcfg.get("size", 12)), seed=self.seed,
                           config=wcfg)

        # Configuración del juego de señales (antes de crear agentes: la
        # política lingüística global se propaga a cada mente).
        lcfg = dict(config.get("language", {}))
        self.language_enabled = bool(lcfg.get("enabled", True))
        self.game = lang.SignalingGame(lcfg, rng=random.Random(self.seed + 7)) \
            if self.language_enabled else None
        self.round_every = int(lcfg.get("round_every", 2))
        self.speak_cooldown = int(lcfg.get("speak_cooldown", 10))

        self.agents: List[Agent] = []
        for i, acfg in enumerate(config.get("agents", [])):
            acfg = dict(acfg)
            if "language_policy_mode" not in acfg and "language_policy" not in acfg:
                acfg["language_policy_mode"] = lcfg.get("policy", "factored")
            agent = Agent(acfg, db_path, seed=self.seed + 100 * (i + 1))
            self.agents.append(agent)
            spawn = self.world.spawns[i % len(self.world.spawns)]
            self.world.agent_pos[agent.id] = tuple(spawn)
            self.world.emit("SPAWN", {"agent": agent.id, "x": spawn[0], "y": spawn[1]})

        self.metrics = RunMetrics()
        self.tick = 0
        self._speaker_idx = 0
        self._last_checkpoint = -1

        scfg = config.get("sim", {})
        self.checkpoint_every = int(scfg.get("checkpoint_every", 500))
        self.housekeeping_every = int(scfg.get("housekeeping_every", 100))
        self.expansion_check_every = int(scfg.get("expansion_check_every", 100))
        self.expansion_cfg = dict(scfg.get("expansion", {"enabled": True,
                                                         "min_foraging": 0.55,
                                                         "min_verified_facts": 6}))
        self.region_b_unlocked = any(r.unlocked for r in self.world.regions
                                     if r.id == "B")

        if resume:
            self._resume()

    # ------------------------------------------------------------------ #
    # Persistencia / reanudación
    # ------------------------------------------------------------------ #
    def _resume(self) -> None:
        for agent in self.agents:
            agent.memory.load_q()
            agent.load_policies()
            snaps = agent.memory.list_snapshots()
            if snaps:
                state = agent.memory.load_snapshot(snaps[-1]["id"])
                if state:
                    agent.load_internal_state(state)

    def checkpoint(self) -> None:
        for agent in self.agents:
            agent.memory.persist_q()
            agent.memory.save_policy("lang_send", agent.lang_send.to_dict())
            agent.memory.save_policy("lang_recv", agent.lang_recv.to_dict())
            agent.memory.snapshot("checkpoint", agent.serialize_state(), self.tick)
        self._last_checkpoint = self.tick

    def close(self) -> None:
        self.checkpoint()
        for agent in self.agents:
            agent.memory.close()
        self.log.close()

    # ------------------------------------------------------------------ #
    # Aplicación de acciones (recompensas definidas por el entorno)
    # ------------------------------------------------------------------ #
    def _agent_by_id(self, agent_id: str) -> Optional[Agent]:
        return next((a for a in self.agents if a.id == agent_id), None)

    def apply_action(self, agent: Agent, action: str):
        events, reward, info = [], 0.0, {"world_size": self.world.size}
        pos = self.world.agent_pos[agent.id]

        if action in MOVE_DELTAS:
            dx, dy = MOVE_DELTAS[action]
            nx, ny = pos[0] + dx, pos[1] + dy
            if self.world.passable(nx, ny):
                self.world.agent_pos[agent.id] = (nx, ny)
                events.append(self.world.emit("MOVED",
                                              {"agent": agent.id, "x": nx, "y": ny}))
                reward = -0.01
            else:
                events.append(self.world.emit("BLOCKED",
                                              {"agent": agent.id, "x": pos[0], "y": pos[1]}))
                reward = -0.06
        elif action == "pick":
            obj = self.world.object_at(pos, available_only=True)
            if obj is not None:
                self.world.consume(obj)
                events.append(self.world.emit(
                    "PICKED", {"agent": agent.id, "obj_type": obj.obj_type,
                               "x": obj.x, "y": obj.y, "value": obj.value}))
                reward = 1.0
                info["picked"] = True
                info["obj_type"] = obj.obj_type
                info["energy_gain"] = obj.value
            else:
                events.append(self.world.emit(
                    "PICK_FAILED", {"agent": agent.id, "x": pos[0], "y": pos[1]}))
                reward = -0.12
                info["picked"] = False
        elif action == "rest":
            events.append(self.world.emit("REST", {"agent": agent.id}))
            reward = 0.0
        elif action == "share":
            others = [o for o in self.agents if o.id != agent.id
                      and self.world.agent_pos[o.id] == pos]
            if others:
                other = others[0]
                result = transfer_knowledge(agent, other, self.tick)
                events.append(self.world.emit(
                    "SHARED", {"agent": agent.id, "to": other.id,
                               "items": len(result["items"])}))
                reward = 0.1
                other.add_reward(0.05)
            else:
                events.append(self.world.emit(
                    "SHARE_FAILED", {"agent": agent.id, "x": pos[0], "y": pos[1]}))
                reward = -0.08
        elif action == "speak":
            # Canal de comunicación con tiempo de recuperación: hablar tiene
            # un coste de oportunidad (no se puede monopolizar el canal).
            if self.game is not None and \
                    self.tick - agent._last_speak_tick >= self.speak_cooldown:
                agent._last_speak_tick = self.tick
                events.append(self.world.emit("SPOKE", {"agent": agent.id}))
                reward = 0.03
                info["spoke"] = True
            else:
                reward = -0.05
        else:
            reward = -0.05
        return events, reward, info

    # ------------------------------------------------------------------ #
    # Ronda de lenguaje
    # ------------------------------------------------------------------ #
    def _language_round(self, speaker: Agent, listener: Agent,
                        forced_context=None, q_reward: bool = False) -> Optional[dict]:
        """Ronda de señales.

        q_reward=True solo cuando la ronda la provoca la acción 'speak'
        elegida por el hablante: así la utilidad de los símbolos queda ligada a
        una decisión instrumental del agente. Las rondas periódicas
        actualizan las políticas lingüísticas y las relaciones, pero no
        contaminan la tabla Q de acciones físicas.
        """
        if self.game is None:
            return None
        mode = self.game.mode
        if forced_context is not None:
            context, train = forced_context, True
        elif mode == "controlled":
            context, train = self.game.sample_context()
        else:
            context = self.game.ground_context(speaker)
            if context is None:
                context, train = self.game.sample_context()
            else:
                train = True
        rec = self.game.round(speaker, listener, context, self.tick,
                              train=train, mode=mode)
        self.log.log_message(rec["tick"], rec["sender"], rec["receiver"],
                             rec["symbol"], rec["context"], rec["choice"],
                             rec["success"], rec["train"], rec["mode"])
        self.metrics.record_comm(rec["success"], self.tick)
        # Recompensa instrumental solo si el hablante eligió hablar.
        if q_reward:
            r = 0.15 if rec["success"] else -0.05
            speaker.add_reward(r)
        # Estados internos y relaciones por el resultado comunicativo.
        speaker.update_relation(listener.id, "message", rec["success"], self.tick)
        listener.update_relation(speaker.id, "message", rec["success"], self.tick)
        self.world.emit("MESSAGE_OK" if rec["success"] else "MESSAGE_FAIL",
                        {"sender": speaker.id, "receiver": listener.id,
                         "symbol": rec["symbol"]})
        return rec

    # ------------------------------------------------------------------ #
    # Expansión por capacidades (verificación contra la verdad del mundo)
    # ------------------------------------------------------------------ #
    def verified_facts(self, agent: Agent) -> int:
        count = 0
        for fact in agent.memory.semantic_facts(prefix="source:"):
            v = fact["value"]
            if v.get("kind") != "source" or fact["evidence"] < 2:
                continue
            try:
                loc = v.get("location", "")
                fx, fy = (int(p) for p in loc.split(","))
            except (ValueError, AttributeError):
                continue
            # Verificación contra la verdad: ¿existe un objeto de ese tipo ahí?
            obj = self.world.object_at((fx, fy))
            if obj is not None and obj.obj_type == v.get("obj_type"):
                count += 1
        return count

    def capability_report(self) -> dict:
        report = {
            "foraging_success": {a.id: self.metrics.foraging_success(a.id)
                                 for a in self.agents},
            "avg_energy": {a.id: self.metrics.avg_energy(a.id) for a in self.agents},
            "verified_facts": {a.id: self.verified_facts(a) for a in self.agents},
            "comm_success": self.metrics.comm_success(),
            "coverage": {a.id: len(a.cognitive_map) / (self.world.size ** 2)
                         for a in self.agents},
            "tick": self.tick,
        }
        return report

    def check_expansion(self) -> Optional[dict]:
        if not self.expansion_cfg.get("enabled", True) or self.region_b_unlocked:
            return None
        report = self.capability_report()
        min_foraging = float(self.expansion_cfg.get("min_foraging", 0.55))
        min_facts = int(self.expansion_cfg.get("min_verified_facts", 6))
        foraging_values = [v for v in report["foraging_success"].values()
                           if v is not None]
        ok_foraging = (len(foraging_values) == len(self.agents)
                       and all(v >= min_foraging for v in foraging_values))
        ok_facts = all(v >= min_facts for v in report["verified_facts"].values())
        if ok_foraging and ok_facts:
            ev = self.world.unlock_region("B")
            if ev is not None:
                self.region_b_unlocked = True
                return {"unlocked": True, "report": report, "event": ev.to_dict()}
        return None

    # ------------------------------------------------------------------ #
    # Propuestas de cambio (prueba en entorno aislado)
    # ------------------------------------------------------------------ #
    TUNABLE_PARAMS = (
        "world.resources.food.regrow_ticks",
        "world.resources.water.regrow_ticks",
        "world.resources.food.count",
        "language.round_every",
    )

    def propose_change(self, description: str, patch: Dict[str, object]) -> int:
        for k in patch:
            if k not in self.TUNABLE_PARAMS:
                raise ValueError(
                    f"Parámetro no modificable por propuesta: {k!r}. "
                    f"Las reglas fundamentales del simulador no son editables; "
                    f"tunables: {self.TUNABLE_PARAMS}")
        return self.log.propose(description, patch)

    def sandbox_test(self, proposal_id: int, ticks: int = 300) -> dict:
        """Evalúa una propuesta en un simulador aislado con la misma semilla."""
        import tempfile
        proposal = self.log.get_proposal(proposal_id)
        if proposal is None:
            raise ValueError("Propuesta inexistente")
        cfg = apply_patch(self.config, proposal["patch"])
        with tempfile.TemporaryDirectory() as tmp:
            sandbox_db = os.path.join(tmp, "sandbox.db")
            sim = Simulator(cfg, sandbox_db, self.seed)
            sim.run(ticks)
            sandbox = {"foraging": sim.metrics.to_dict()["foraging_success"],
                       "comm_success": sim.metrics.comm_success(),
                       "db_bytes": db_size_bytes(sandbox_db)}
            sim.close()
        baseline = {"foraging": self.metrics.to_dict()["foraging_success"],
                    "comm_success": self.metrics.comm_success()}
        result = {"proposal_id": proposal_id, "ticks": ticks,
                  "sandbox": sandbox, "baseline": baseline}
        self.log.set_proposal_status(proposal_id, "sandboxed", result)
        return result

    def approve_proposal(self, proposal_id: int) -> dict:
        proposal = self.log.get_proposal(proposal_id)
        if proposal is None or proposal["status"] != "sandboxed":
            raise ValueError("La propuesta debe estar validada en sandbox antes"
                             " de aprobarse")
        self.config = apply_patch(self.config, proposal["patch"])
        self.log.set_proposal_status(proposal_id, "approved")
        self.world.emit("RULE_CHANGE_APPROVED",
                        {"proposal_id": proposal_id, "patch": proposal["patch"]})
        return {"approved": True, "patch": proposal["patch"]}

    # ------------------------------------------------------------------ #
    # Bucle principal
    # ------------------------------------------------------------------ #
    def step(self) -> None:
        self.tick += 1
        self.world.tick = self.tick
        self.metrics.set_tick(self.tick)

        for agent in self.agents:
            obs, new_cells = agent.perceive(self.world)
            action = agent.decide(obs, self.tick)
            events, reward, info = self.apply_action(agent, action)
            if info.get("spoke") and self.game is not None:
                others = [o for o in self.agents if o.id != agent.id]
                if others:
                    self._language_round(agent, others[0], q_reward=True)
            agent.apply_feedback(action, reward, info, events, new_cells, self.tick)
            self.metrics.record(agent.id, action, reward, info,
                                agent.internal.energy)
            # Encuentros: familiaridad al coincidir en una celda.
            for other in self.agents:
                if other.id != agent.id and \
                        self.world.agent_pos[other.id] == self.world.agent_pos[agent.id]:
                    agent.update_relation(other.id, "meet", True, self.tick)

        # Ronda periódica de señales (roles alternos).
        if self.game is not None and self.tick % self.round_every == 0:
            speaker = self.agents[self._speaker_idx % len(self.agents)]
            listener = self.agents[(self._speaker_idx + 1) % len(self.agents)]
            if speaker.id != listener.id:
                self._language_round(speaker, listener)
            self._speaker_idx += 1

        self.world.regrow_tick()

        # Mantenimiento de memoria (consolidación, presupuesto, checkpoint).
        if self.tick % self.housekeeping_every == 0:
            for agent in self.agents:
                m = agent.memory
                if m.enabled and m.cfg.get("consolidation_every"):
                    if self.tick % int(m.cfg["consolidation_every"]) == 0:
                        m.consolidate(self.tick)
                if m.enabled:
                    m.enforce_budget()
        if self.tick % self.checkpoint_every == 0:
            self.checkpoint()

        # Expansión por capacidades.
        if self.tick % self.expansion_check_every == 0:
            self.check_expansion()

        self.log.log_events(self.world.events[-12:])

    def run(self, n: int, progress_every: Optional[int] = None) -> None:
        for i in range(n):
            self.step()
            if progress_every and (i + 1) % progress_every == 0:
                print(f"  tick {self.tick}", end="\r")

    # ------------------------------------------------------------------ #
    # Estado para la interfaz de observación (vista de investigador)
    # ------------------------------------------------------------------ #
    def state_snapshot(self) -> dict:
        agents_state = []
        for agent in self.agents:
            agents_state.append({
                "id": agent.id,
                "pos": list(self.world.agent_pos[agent.id]),
                "vision": agent.perception_radius,
                "internal": {
                    "curiosity": round(agent.internal.curiosity, 3),
                    "frustration": round(agent.internal.frustration, 3),
                    "satisfaction": round(agent.internal.satisfaction, 3),
                    "energy": round(agent.internal.energy, 3),
                    "relations": {k: {kk: round(vv, 3) for kk, vv in v.items()}
                                  for k, v in agent.internal.relations.items()},
                },
                "goal_hint": None,
                "memory": agent.memory.stats(),
                "cognitive_map_size": len(agent.cognitive_map),
                "experience_count": agent.experience_count,
            })
        snapshot = {
            "tick": self.tick,
            "world": self.world.to_dict(),
            "agents": agents_state,
            "metrics": self.metrics.to_dict(),
            "language": self.game.metrics(self.agents[0]) if self.game else None,
            "recent_messages": self.log.recent_messages(40),
            "recent_events": [
                {"seq": e["seq"], "tick": e["tick"], "type": e["type"],
                 "data": e["data"]} for e in self.log.recent_events(40)],
            "semantic_facts": {a.id: a.memory.semantic_facts(prefix="source:")[:12]
                               for a in self.agents},
            "proposals": "use_api",
        }
        return snapshot
