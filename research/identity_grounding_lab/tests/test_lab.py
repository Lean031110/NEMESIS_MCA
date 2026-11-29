import unittest
from dataclasses import replace

from identity_lab.__main__ import summarize_rows
from identity_lab.core import (
    DIM, ActiveProbabilisticAgent, LabeledEvent, LearnedMetric, NoMemoryAgent,
    Observation, ProbabilisticAgent, PrototypeAgent, ReferentialGrounder, SCENARIOS,
    TemporalMemoryAgent, evaluate, make_stream, public_observation_dict,
    run_language_seed, run_seed, train_metric,
)

class IdentityLabTests(unittest.TestCase):
    def test_summary_includes_optional_numeric_metrics_after_null_rows(self):
        rows = [
            {"scenario": "secuencial", "agent": "activo", "seed": 11,
             "compression_memory_reduction_fraction": None},
            {"scenario": "secuencial", "agent": "activo", "seed": 23,
             "compression_memory_reduction_fraction": 0.6},
        ]
        result = summarize_rows(rows)[0]
        self.assertEqual(result["compression_memory_reduction_fraction_mean"], 0.6)
        self.assertEqual(result["compression_memory_reduction_fraction_sd"], 0.0)

    def test_agent_packet_has_no_truth_fields(self):
        event = make_stream("reconocimiento_sencillo", 11)[0]
        self.assertFalse(hasattr(event.observation, "truth_id"))
        self.assertFalse(hasattr(event.observation, "persistent_id"))
        self.assertFalse(hasattr(event.observation, "category"))
        self.assertEqual(len(event.observation.features), DIM)
        visible = public_observation_dict(event.observation)
        self.assertNotIn("truth_id", visible)
        self.assertNotIn("persistent_id", visible)

    def test_stream_is_deterministic_for_fixed_seed(self):
        a = make_stream("cambios_apariencia", 23)
        b = make_stream("cambios_apariencia", 23)
        self.assertEqual(a, b)
        self.assertNotEqual(a, make_stream("cambios_apariencia", 24))

    def test_permuting_evaluator_labels_cannot_change_agent_decisions(self):
        stream = make_stream("reaparicion", 37)
        permuted = [replace(e, truth_id=f"relabeled_{i}") for i, e in enumerate(stream)]
        self.assertEqual([e.observation for e in stream], [e.observation for e in permuted])
        # Decisions are a pure function of observations and agent memory; truth
        # labels exist only in LabeledEvent and are not accepted by observe().
        outputs = []
        for source in (stream, permuted):
            agent = ProbabilisticAgent()
            run = []
            for event in source:
                run.append(agent.observe(event.observation))
            outputs.append(run)
        self.assertEqual(outputs[0], outputs[1])

    def test_no_memory_cannot_reidentify(self):
        obs = make_stream("reconocimiento_sencillo", 11)[0].observation
        key, confidence, action = NoMemoryAgent().observe(obs)
        self.assertIsNone(key)
        self.assertEqual(confidence, 0.0)
        self.assertIsNone(action)

    def test_probabilistic_agent_abstains_on_observed_indistinguishables(self):
        obs = make_stream("indistinguibles", 11)[0].observation
        agent = ProbabilisticAgent()
        key, _, _ = agent.observe(obs)
        self.assertIsNone(key)
        self.assertEqual(len(agent.items), 0)
        ambiguous = Observation(obs.features, 1, "new-opaque", obs.position,
                                obs.motion, obs.visible_fraction, 2)
        key2, confidence, _ = agent.observe(ambiguous)
        self.assertIsNone(key2)
        self.assertGreaterEqual(confidence, 0.0)

    def test_temporal_agent_uses_observed_motion_to_keep_crossing_tracks_separate(self):
        stream = make_stream("personajes_parecidos", 11)
        agent = TemporalMemoryAgent()
        keys = [agent.observe(event.observation)[0] for event in stream[:4]]
        self.assertEqual(keys[0], keys[2])
        self.assertEqual(keys[1], keys[3])
        self.assertNotEqual(keys[0], keys[1])

    def test_temporal_prediction_uses_candidate_motion_not_query_motion(self):
        features = (0.4,) * DIM
        def observation(episode, position, motion, ref):
            return Observation(features, episode, ref, position, motion, 1.0)
        agent = TemporalMemoryAgent()
        key_a, _, _ = agent.observe(observation(0, (0.10, 0.5), (0.05, 0.0), "a0"))
        key_b, _, _ = agent.observe(observation(0, (0.90, 0.5), (-0.05, 0.0), "b0"))
        key_a_again, _, _ = agent.observe(observation(1, (0.15, 0.5), (-0.75, 0.0), "a1"))
        self.assertNotEqual(key_a, key_b)
        self.assertEqual(key_a_again, key_a)

    def test_active_agent_does_not_invent_twin_identity(self):
        obs = make_stream("indistinguibles", 11)[0].observation
        agent = ActiveProbabilisticAgent()
        key, _, _ = agent.observe(obs)
        self.assertIsNone(key)
        self.assertEqual(agent.items, {})

    def test_referential_grounder_learns_observed_gaze_and_abstains_on_duplicate(self):
        stream = make_stream("referencias_linguisticas", 11)
        grounder = ReferentialGrounder()
        for event in stream:
            if event.observation.gaze:
                grounder.observe(event.observation)
        query = next(e.observation for e in stream if e.observation.gaze is None and e.observation.similar_visible_count == 1)
        idx, _, action = grounder.observe(query)
        self.assertIsNotNone(idx)
        self.assertIsNone(action)
        ambiguous = stream[-1].observation
        idx, _, action = grounder.observe(ambiguous)
        self.assertIsNone(idx)
        self.assertEqual(action, "ask_clarification")

    def test_referential_grounder_abstains_when_all_candidates_are_out_of_distribution(self):
        grounder = ReferentialGrounder()
        demo = Observation((0.0,) * DIM, 0, "demo", (0.0, 0.0), (0.0, 0.0), 1.0,
                           utterance="rojo", gaze=(0.5, 0.5),
                           scene_features=((0.0,) * DIM,), scene_positions=((0.5, 0.5),))
        grounder.observe(demo)
        query = Observation((0.0,) * DIM, 1, "query", (0.0, 0.0), (0.0, 0.0), 1.0,
                            utterance="rojo", scene_features=((50.0,) * DIM,))
        index, confidence, action = grounder.observe(query)
        self.assertIsNone(index)
        self.assertEqual(confidence, 0.0)
        self.assertEqual(action, "ask_clarification")

    def test_abstention_is_not_counted_as_a_false_split(self):
        stream = make_stream("reconocimiento_sencillo", 11)
        repeated = [LabeledEvent(stream[i].observation, "same", "reconocimiento_sencillo")
                    for i in (0, 4)]
        row = evaluate("sin_memoria", NoMemoryAgent(), repeated)
        self.assertEqual(row["abstention_rate"], 1.0)
        self.assertEqual(row["false_splits"], 0)
        self.assertEqual(row["false_split_rate"], 0.0)
        self.assertEqual(row["pair_coverage"], 0.0)

    def test_empty_evaluation_returns_defined_zero_latency_metrics(self):
        row = evaluate("prototipos", PrototypeAgent(), [])
        self.assertEqual(row["n_observations"], 0)
        self.assertEqual(row["latency_ms_mean"], 0.0)
        self.assertEqual(row["latency_ms_p95"], 0.0)
        self.assertEqual(row["cpu_ms_per_observation"], 0.0)
        self.assertIsNone(row["learning_exposures"])

    def test_compression_packs_centers_and_reduces_logical_payload(self):
        agent = PrototypeAgent()
        for event in make_stream("reconocimiento_sencillo", 11)[:4]:
            agent.observe(event.observation)
        before = agent.memory_bytes()
        agent.compress()
        item = next(iter(agent.items.values()))
        self.assertEqual(len(item.quantized_center), (DIM + 1) // 2)
        self.assertEqual(item.center, [])
        self.assertLess(agent.memory_bytes(), before)
        with self.assertRaises(RuntimeError):
            agent.observe(event.observation)

    def test_learned_metric_is_deterministic_and_compact(self):
        a = train_metric(41)
        b = train_metric(41)
        self.assertEqual(a.weights, b.weights)
        self.assertEqual(len(a.embed((0.1,) * DIM)), DIM)
        self.assertNotEqual(a.weights, LearnedMetric().weights)

    def test_all_scenarios_and_oracle_present(self):
        rows = run_seed(11)
        self.assertEqual({r["scenario"] for r in rows}, set(SCENARIOS) - {"referencias_linguisticas"})
        self.assertEqual(SCENARIOS[:6], (
            "reconocimiento_sencillo", "cambios_apariencia", "indistinguibles",
            "personajes_parecidos", "reaparicion", "aprendizaje_secuencial",
        ))
        self.assertEqual(SCENARIOS[6], "referencias_linguisticas")
        self.assertIn("oraculo_evaluativo", {r["agent"] for r in rows})
        self.assertEqual(len(rows), (len(SCENARIOS) - 1) * 8)
        self.assertTrue(all(r["language_accuracy"] is None for r in rows))

    def test_language_scene_aggregate_is_not_scored_as_identity(self):
        rows = run_seed(23)
        self.assertNotIn("referencias_linguisticas", {r["scenario"] for r in rows})
        language = run_language_seed(23)
        self.assertEqual(language["scenario"], "referencias_linguisticas")

    def test_active_sequential_memory_records_tentative_hypotheses(self):
        row = next(r for r in run_seed(11)
                   if r["scenario"] == "aprendizaje_secuencial"
                   and r["agent"] == "identificacion_activa")
        self.assertGreater(row["memory_bytes_before_compression"], 0)
        self.assertGreater(row["memory_records"], 0)
        self.assertLessEqual(row["active_followup_correct"], row["active_followup_resolved"])
        self.assertLessEqual(row["active_followup_resolved"], row["active_actions"])

    def test_language_metrics_are_reported_as_separate_component(self):
        row = run_language_seed(11)
        self.assertEqual(row["component"], "grounding_referencial")
        self.assertEqual(row["n_queries"], 5)
        self.assertEqual(row["n_ambiguous_abstentions"], 1)
        self.assertGreaterEqual(row["conditional_accuracy"], 0.8)

    def test_oracle_is_not_a_product_agent(self):
        from identity_lab.core import OracleAgent
        self.assertFalse(issubclass(OracleAgent, NoMemoryAgent))
        self.assertFalse(hasattr(OracleAgent, "observe"))

if __name__ == "__main__":
    unittest.main()
