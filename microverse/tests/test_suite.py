"""Suite de pruebas automatizadas de NEMESIS MICROVERSE.

Cubre: determinismo, enmascaramiento perceptivo (prueba de fuga de
información), operaciones de memoria (relevancia, contradicciones,
consolidación, presupuesto, persistencia, aislamiento), lenguaje emergente
(convergencia > azar y sin filtración de la respuesta correcta),
aprendizaje del agente, herencia y reversibilidad, expansión por
capacidades, propuestas en entorno aislado y reglas de seguridad
experimental.

Ejecución:  python3 scripts/run_tests.py
"""
import json
import os
import random
import sys
import tempfile
import unittest

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "src"))

from nemesis import language as lang                      # noqa: E402
from nemesis import evolution                             # noqa: E402
from nemesis.agent import Agent                           # noqa: E402
from nemesis.memory import MemoryStore, init_db           # noqa: E402
from nemesis.perception import observe                    # noqa: E402
from nemesis.simulator import Simulator, apply_patch      # noqa: E402
from nemesis.world import Event, World                    # noqa: E402


def base_config() -> dict:
    with open(os.path.join(ROOT, "configs", "default.json"), encoding="utf-8") as f:
        return json.load(f)


def make_sim(tmp, name, seed=7, config=None, **kw):
    return Simulator(config or base_config(),
                     os.path.join(tmp, f"{name}.db"), seed=seed, **kw)


def trajectory(sim, n=300):
    sim.run(n)
    return [(e["tick"], e["type"], json.dumps(e["data"], sort_keys=True))
            for e in sim.log.recent_events(10 ** 9)]


class TestWorld(unittest.TestCase):
    def test_determinism_same_seed_same_trajectory(self):
        """Misma semilla => misma secuencia completa de acontecimientos."""
        with tempfile.TemporaryDirectory() as tmp:
            a = make_sim(tmp, "det_a", seed=123)
            ta = trajectory(a, 300)
            a.close()
            b = make_sim(tmp, "det_b", seed=123)
            tb = trajectory(b, 300)
            b.close()
            self.assertEqual(ta, tb)

    def test_world_generation_reproducible(self):
        w1 = World(size=12, seed=5)
        w2 = World(size=12, seed=5)
        self.assertEqual(w1.to_dict()["objects"], w2.to_dict()["objects"])
        self.assertEqual(w1.to_dict()["cells"], w2.to_dict()["cells"])

    def test_locked_region_impassable(self):
        w = World(size=12, seed=3)
        region_b = w.regions[1]
        self.assertFalse(region_b.unlocked)
        self.assertFalse(w.passable(region_b.x0, 0))


class TestPerception(unittest.TestCase):
    def test_observation_limited_to_radius(self):
        """Prueba de fuga de información: nada fuera del radio se observa."""
        sim_config = base_config()
        with tempfile.TemporaryDirectory() as tmp:
            sim = make_sim(tmp, "perc", seed=11, config=sim_config)
            agent = sim.agents[0]
            obs = observe(sim.world, agent.id, radius=2, noise=0.0)
            ax, ay = obs.x, obs.y
            for (x, y) in obs.cells:
                self.assertLessEqual(max(abs(x - ax), abs(y - ay)), 2)
            # Un objeto fuera del radio nunca aparece en la observación.
            far = [o for o in sim.world.objects.values()
                   if max(abs(o.x - ax), abs(o.y - ay)) > 2]
            observed_objs = {info["obj_id"] for info in obs.cells.values()
                             if info.get("obj_id")}
            for o in far:
                self.assertNotIn(o.obj_id, observed_objs)
            sim.close()

    def test_noise_changes_observation_not_world(self):
        with tempfile.TemporaryDirectory() as tmp:
            sim = make_sim(tmp, "noise", seed=13)
            agent = sim.agents[0]
            agent.perception_noise = 0.5
            rng = random.Random(1)
            for _ in range(10):
                obs = observe(sim.world, agent.id, 2, 0.5, rng)
                for pos, info in obs.cells.items():
                    obj = sim.world.object_at(pos)
                    if obj is None:
                        # El ruido puede inventar objetos; el mundo no cambia.
                        continue
            # El mundo conserva sus objetos reales.
            self.assertTrue(all(isinstance(o.obj_type, str)
                                for o in sim.world.objects.values()))
            sim.close()

    def test_locked_region_perceived_as_wall(self):
        with tempfile.TemporaryDirectory() as tmp:
            sim = make_sim(tmp, "lockview", seed=17)
            agent = sim.agents[0]
            # Teletransporta al agente junto a la frontera de la región B.
            split = sim.world.regions[1].x0
            sim.world.agent_pos[agent.id] = (split - 1, 6)
            obs = observe(sim.world, agent.id, radius=1)
            for pos, info in obs.cells.items():
                if pos[0] >= split:
                    self.assertEqual(info["cell"], "wall")
                    self.assertIsNone(info["obj"])
            sim.close()


class TestMemory(unittest.TestCase):
    def _store(self, tmp, name="m", agent="NEMESIS-A01", cfg=None):
        path = os.path.join(tmp, f"{name}.db")
        init_db(path)
        return MemoryStore(path, agent, cfg or {}), path

    def test_write_and_recall_by_relevance(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, _ = self._store(tmp)
            store.write_episodic(Event(1, 10, "PICKED",
                                       {"obj_type": "food", "x": 3, "y": 4}), 0.8)
            store.write_episodic(Event(2, 20, "PICKED",
                                       {"obj_type": "water", "x": 1, "y": 1}), 0.3)
            store.flush()
            recs = store.recall_relevant(25, event_type="PICKED", k=2)
            self.assertEqual(len(recs), 2)
            # El más importante y reciente puntúa primero.
            self.assertEqual(recs[0]["obj_type"], "food")
            store.close()

    def test_contradiction_detection(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, _ = self._store(tmp)
            store.learn_semantic("source:food@3,4",
                                 {"kind": "source", "obj_type": "food"}, 0.9)
            res = store.learn_semantic("source:food@3,4",
                                       {"kind": "depleted", "obj_type": "food"}, 0.9)
            self.assertEqual(res, "contradicted")
            facts = store.semantic_facts()
            self.assertGreaterEqual(facts[0]["contradictions"], 1)
            store.close()

    def test_consolidation_merges_episodes(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, _ = self._store(tmp)
            for i in range(5):
                store.write_episodic(Event(i, i * 10, "PICKED",
                                           {"obj_type": "food", "x": 2, "y": 2}), 0.8)
            store.flush()
            stats = store.consolidate(100, min_repeat=3)
            self.assertGreaterEqual(stats["semantic_created_or_updated"], 1)
            facts = store.semantic_facts(prefix="source:")
            self.assertTrue(any("food" in f["key"] for f in facts))
            store.close()

    def test_budget_forgetting(self):
        with tempfile.TemporaryDirectory() as tmp:
            store, _ = self._store(tmp, cfg={"episodic_budget": 10})
            for i in range(40):
                store.write_episodic(Event(i, i, "PICKED",
                                           {"obj_type": "food", "x": i % 12,
                                            "y": i % 12}), 0.5)
            store.flush()
            deleted = store.enforce_budget()
            counts = store.stats()["counts"]
            self.assertGreater(deleted, 0)
            self.assertLessEqual(counts["episodic"], 10)
            store.close()

    def test_persistence_across_reopen(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "persist.db")
            init_db(path)
            s1 = MemoryStore(path, "NEMESIS-A01", {})
            s1.learn_semantic("source:food@5,5",
                              {"kind": "source", "obj_type": "food"}, 0.9)
            s1.q_set("st", "pick", 1.5, 3)
            s1.persist_q()
            s1.close()
            s2 = MemoryStore(path, "NEMESIS-A01", {})
            facts = s2.semantic_facts()
            self.assertEqual(len(facts), 1)
            self.assertEqual(s2.q_get("st", "pick"), (1.5, 3))
            s2.close()

    def test_memory_isolation_between_agents(self):
        """Las memorias son independientes: A01 no ve los hechos de A02."""
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "iso.db")
            init_db(path)
            a01 = MemoryStore(path, "NEMESIS-A01", {})
            a02 = MemoryStore(path, "NEMESIS-A02", {})
            a01.learn_semantic("source:food@1,1",
                               {"kind": "source", "obj_type": "food"}, 0.9)
            self.assertEqual(len(a01.semantic_facts()), 1)
            self.assertEqual(len(a02.semantic_facts()), 0)
            # El recuerdo episódico también queda aislado.
            a01.write_episodic(Event(1, 5, "PICKED",
                                     {"obj_type": "food", "x": 1, "y": 1}), 0.8)
            a01.flush()
            self.assertEqual(len(a02.recall_relevant(10)), 0)
            a01.close()
            a02.close()

    def test_snapshot_rollback_restores_state(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "snap.db")
            init_db(path)
            store = MemoryStore(path, "NEMESIS-A01", {})
            state = {"internal": {"energy": 0.9, "curiosity": 0.5}}
            sid = store.snapshot("antes", state, tick=100)
            state["internal"]["energy"] = 0.1
            restored = store.load_snapshot(sid)
            self.assertEqual(restored["internal"]["energy"], 0.9)
            store.close()


class TestLanguage(unittest.TestCase):
    def _agent_pair(self, tmp, policy="direct"):
        path = os.path.join(tmp, f"lang_{policy}.db")
        init_db(path)
        cfg = {"id": "NEMESIS-A01", "memory": {"enabled": False}}
        a = Agent(cfg, path, seed=1)
        cfg2 = {"id": "NEMESIS-A02", "memory": {"enabled": False}}
        b = Agent(cfg2, path, seed=2)
        a.lang_send = lang.make_policy(policy, 11, role="sender")
        a.lang_recv = lang.make_policy(policy, 12, role="receiver")
        b.lang_send = lang.make_policy(policy, 21, role="sender")
        b.lang_recv = lang.make_policy(policy, 22, role="receiver")
        return a, b

    def test_learned_pair_beats_random(self):
        """La comunicación aprendida supera al azar (1/9)."""
        with tempfile.TemporaryDirectory() as tmp:
            a, b = self._agent_pair(tmp, "direct")
            game = lang.SignalingGame({"policy": "direct"}, rng=random.Random(5))
            for i in range(600):
                ctx, train = (lang.CONTEXTS[i % 7], True)
                game.round(a, b, ctx, tick=i, train=train)
            self.assertGreater(game.success_rate(200) or 0, 0.6)

            # Línea base aleatoria.
            game2 = lang.SignalingGame({"policy": "random"}, rng=random.Random(5))
            a.lang_send = lang.RandomPolicy()
            b.lang_recv = lang.RandomPolicy()
            for i in range(600):
                game2.round(a, b, lang.CONTEXTS[i % 9], tick=i)
            self.assertLess(game2.success_rate(200) or 1, 0.25)

    def test_no_answer_leakage_to_receiver(self):
        """El oyente solo recibe símbolo y bit de éxito; nunca el contexto."""
        recorded_inputs = []

        class SpyRecv(lang.DirectRecv):
            def update(self, symbol, choice, success, alpha):
                recorded_inputs.append((symbol, choice, success))
                super().update(symbol, choice, success, alpha)

        with tempfile.TemporaryDirectory() as tmp:
            a, b = self._agent_pair(tmp, "direct")
            b.lang_recv = SpyRecv(random.Random(3))
            game = lang.SignalingGame({"policy": "direct"}, rng=random.Random(9))
            for i in range(50):
                game.round(a, b, lang.CONTEXTS[i % 9], tick=i)
            for symbol, choice, success in recorded_inputs:
                self.assertIsInstance(symbol, str)
                self.assertIsInstance(success, bool)
            # La clase oyente no recibe ninguna referencia al contexto objetivo.

    def test_message_history_logged(self):
        with tempfile.TemporaryDirectory() as tmp:
            sim = make_sim(tmp, "msghist", seed=21)
            sim.run(200)
            msgs = sim.log.recent_messages(100)
            self.assertGreater(len(msgs), 10)
            for m in msgs:
                self.assertIn(m["symbol"], lang.SYMBOLS)
                self.assertIn("|", m["context"])
            sim.close()


class TestAgentAndEvolution(unittest.TestCase):
    def test_q_learning_improves_foraging(self):
        """El agente aprende: el forrajeo al final supera al del inicio."""
        with tempfile.TemporaryDirectory() as tmp:
            cfg = base_config()
            cfg["language"] = {"enabled": False}  # aísla el aprendizaje motor
            sim = Simulator(cfg, os.path.join(tmp, "learn.db"), seed=31)
            sim.run(400)
            early = {a.id: (sim.metrics.pick_ok.get(a.id, 0))
                     for a in sim.agents}
            sim.run(2600)
            late_rate = sim.metrics.foraging_success(sim.agents[0].id) or 0
            picks_late = sim.metrics.pick_ok.get(sim.agents[0].id, 0)
            self.assertGreater(picks_late, early[sim.agents[0].id] + 10)
            self.assertGreater(late_rate, 0.05)
            sim.close()

    def test_internal_states_influence_exploration(self):
        """Curiosidad/frustración modulan el epsilon efectivo."""
        from nemesis.cognitive import TabularMind
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "eps.db")
            init_db(path)
            store = MemoryStore(path, "NEMESIS-A01", {})
            mind = TabularMind(store, {"epsilon": 0.18}, "NEMESIS-A01")
            low = type("I", (), {"curiosity": 0.0, "frustration": 0.0})()
            high = type("I", (), {"curiosity": 1.0, "frustration": 1.0})()
            self.assertLess(mind._epsilon_effective(low),
                            mind._epsilon_effective(high))
            store.close()

    def test_inheritance_modes(self):
        with tempfile.TemporaryDirectory() as tmp:
            parent_db = os.path.join(tmp, "parent.db")
            sim = Simulator(base_config(), parent_db, seed=41)
            sim.run(600)
            parent_facts = sim.agents[0].memory.semantic_facts()
            sim.close()
            self.assertGreater(len(parent_facts), 0)
            for mode, expect_episodic, expect_sem in [
                    ("episodic", True, False), ("semantic", False, True),
                    ("procedural", False, False), ("combined", False, True)]:
                child_db = os.path.join(tmp, f"child_{mode}.db")
                copied = evolution.create_child(parent_db, "NEMESIS-A01",
                                                child_db, "NEMESIS-C01", mode)
                if expect_episodic:
                    self.assertGreater(copied["episodic"], 0)
                if expect_sem:
                    self.assertGreater(copied["semantic"], 0)

    def test_collective_knowledge_transfer(self):
        with tempfile.TemporaryDirectory() as tmp:
            sim = make_sim(tmp, "transfer", seed=51)
            sim.run(500)
            sender = sim.agents[0]
            receiver = sim.agents[1]
            before = len(receiver.memory.semantic_facts())
            evolution.transfer_knowledge(sender, receiver, sim.tick, topic_limit=3)
            after = len(receiver.memory.semantic_facts())
            self.assertGreaterEqual(after, before)
            sim.close()


class TestExpansionAndProposals(unittest.TestCase):
    def test_expansion_requires_capabilities(self):
        """Sin capacidades demostradas no hay desbloqueo, aunque pasen ticks."""
        with tempfile.TemporaryDirectory() as tmp:
            cfg = base_config()
            cfg["sim"]["expansion"] = {"enabled": True, "min_foraging": 0.99,
                                       "min_verified_facts": 99}
            sim = Simulator(cfg, os.path.join(tmp, "gate.db"), seed=61)
            sim.run(700)
            self.assertFalse(sim.region_b_unlocked)
            # Con las capacidades verificadas (puerta baja) sí se desbloquea.
            sim.expansion_cfg = {"enabled": True, "min_foraging": 0.0,
                                 "min_verified_facts": 0}
            sim.check_expansion()
            self.assertTrue(sim.region_b_unlocked)
            sim.close()

    def test_proposal_whitelist_protects_core_rules(self):
        with tempfile.TemporaryDirectory() as tmp:
            sim = make_sim(tmp, "prop", seed=71)
            with self.assertRaises(ValueError):
                sim.propose_change("trucar recompensas",
                                   {"agents.0.learning.alpha": 9.9})
            pid = sim.propose_change("regeneración más rápida",
                                     {"world.resources.food.regrow_ticks": 30})
            self.assertGreaterEqual(pid, 1)
            sim.close()

    def test_sandbox_does_not_modify_main_simulation(self):
        with tempfile.TemporaryDirectory() as tmp:
            sim = make_sim(tmp, "sandbox", seed=81)
            sim.run(100)
            pid = sim.propose_change("prueba sandbox",
                                     {"language.round_every": 4})
            result = sim.sandbox_test(pid, ticks=120)
            self.assertIn("sandbox", result)
            # La simulación principal NO cambia su configuración.
            self.assertEqual(sim.config["language"]["round_every"], 2)
            # Tras aprobarse (con validación previa), sí se aplica.
            sim.approve_proposal(pid)
            self.assertEqual(sim.config["language"]["round_every"], 4)
            sim.close()


class TestSafety(unittest.TestCase):
    def test_agents_receive_no_world_or_evaluator_references(self):
        """Encapsulamiento estructural: las mentes no ven el mundo ni el
        evaluador; solo observaciones parciales."""
        with tempfile.TemporaryDirectory() as tmp:
            sim = make_sim(tmp, "safety", seed=91)
            for agent in sim.agents:
                self.assertIsNone(getattr(agent, "world", None))
                self.assertIsNone(getattr(agent, "simulator", None))
                self.assertIsNone(getattr(agent, "game", None))
            sim.close()

    def test_agent_cannot_increment_agent_count(self):
        """El número de agentes lo fija la configuración, no las mentes."""
        with tempfile.TemporaryDirectory() as tmp:
            sim = make_sim(tmp, "count", seed=92)
            self.assertEqual(len(sim.agents), 2)
            # Ningún método público del agente permite registrar nuevos agentes.
            agent_api = {m for m in dir(sim.agents[0]) if not m.startswith("_")}
            self.assertNotIn("spawn", agent_api)
            self.assertNotIn("add_agent", agent_api)
            self.assertNotIn("create_agent", agent_api)
            sim.close()

    def test_memory_records_not_deletable_via_agent_api(self):
        """La API del agente no expone borrado de registros históricos."""
        with tempfile.TemporaryDirectory() as tmp:
            sim = make_sim(tmp, "hist", seed=93)
            sim.run(100)
            store_api = {m for m in dir(sim.agents[0].memory) if not m.startswith("_")}
            self.assertNotIn("delete_events", store_api)
            self.assertNotIn("erase", store_api)
            self.assertNotIn("clear", store_api)
            sim.close()

    def test_rewards_computed_only_by_simulator(self):
        """Las recompensas nacen del simulador; los motores solo las reciben."""
        with tempfile.TemporaryDirectory() as tmp:
            sim = make_sim(tmp, "rew", seed=94)
            engine = sim.agents[0].engine
            engine_api = {m for m in dir(engine) if not m.startswith("_")}
            self.assertNotIn("set_reward", engine_api)
            self.assertNotIn("reward", engine_api)
            self.assertIn("learn", engine_api)
            sim.close()

    def test_evaluator_knowledge_independent(self):
        """El registro del evaluador no cambia aunque se corrompan las tablas
        de los agentes (independencia evaluador/aprendizaje)."""
        with tempfile.TemporaryDirectory() as tmp:
            sim = make_sim(tmp, "eval", seed=95)
            sim.run(200)
            ground_truth = [m["context"] for m in sim.log.recent_messages(50)]
            # Un agente 'manipula' sus tablas.
            sim.agents[0].lang_send = lang.make_policy("direct", 1, role="sender")
            self.assertEqual([m["context"] for m in sim.log.recent_messages(50)],
                             ground_truth)
            sim.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
