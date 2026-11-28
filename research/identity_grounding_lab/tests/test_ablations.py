"""Ablaciones, E8 (escalado real) y E9/E10 deben correr de extremo a
extremo."""

import copy

from lab.experiments import (SCENARIOS, ablation_systems, run_once,
                             scaling_benchmark, active_strategy_systems)


def _shrunk(key, n_episodes=2, ticks=60, **over):
    cfg = copy.deepcopy(SCENARIOS[key])
    cfg.n_episodes = n_episodes
    cfg.ticks_per_episode = ticks
    for k, v in over.items():
        setattr(cfg, k, v)
    return cfg


def test_ablation_systems_run():
    cfg = _shrunk("S2_appearance")
    for name, factory in ablation_systems():
        r = run_once("S2_appearance", factory, seed=0, cfg_override=cfg)
        assert "coverage" in r
        assert 0.0 <= r["coverage"] <= 1.0
        assert "selective_accuracy" in r


def test_scaling_benchmark_measures_real_memory():
    """E8 v2: bytes/instancia MEDIDOS (tracemalloc/RSS), no la constante
    216 de la v1."""
    rows = scaling_benchmark()
    assert {r["n_instances"] for r in rows} == {10, 100, 1000, 5000}
    for r in rows:
        assert r["us_per_decision"] > 0
        assert r["traced_bytes_per_instance"] > 0
        assert r["traced_delta_bytes"] > 0
        # la estimación teórica va etiquetada como tal
        assert "estimated_content_bytes_per_instance" in r
        assert "note" in r and "estimación" in r["note"]


def test_active_strategies_same_budget():
    """E9: las cinco estrategias comparten presupuesto (max_actions) y la
    fábrica las produce todas."""
    systems = active_strategy_systems(max_actions=7)
    names = [n for n, _f in systems]
    assert names == ["E9_none", "E9_random", "E9_deterministic",
                     "E9_uncertainty", "E9_oracle"]
    for name, factory in systems:
        sys_ = factory(1)
        assert sys_.max_actions == 7
        assert sys_.strategy in ("none", "random", "deterministic",
                                 "uncertainty", "oracle")
    # la estrategia oráculo declara que necesita la verdad (límite
    # superior retrospectivo); ninguna otra
    needs = {n: f(1).needs_ground_truth for n, f in systems}
    assert needs["E9_oracle"] is True
    assert sum(1 for v in needs.values() if v) == 1


def test_e9_strategies_run_on_twins():
    cfg = _shrunk("S3_twins", 1, 80)
    for name, factory in active_strategy_systems(max_actions=20):
        r = run_once("S3_twins", factory, seed=0, cfg_override=cfg)
        assert "coverage" in r
        assert r["strategy"] in ("none", "random", "deterministic",
                                 "uncertainty", "oracle")
        # presupuesto respetado
        assert r["n_actions_total"] <= 20


def test_none_strategy_acts_never():
    cfg = _shrunk("S3_twins", 1, 80)
    r = run_once("S3_twins", active_strategy_systems(20)[0][1], seed=0,
                 cfg_override=cfg)
    assert r["n_actions_total"] == 0
    assert r["active_cost_per_dec"] == 0.0
