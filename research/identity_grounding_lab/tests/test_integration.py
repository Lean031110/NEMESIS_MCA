"""Integración extremo a extremo (runs reducidos) + mecanismo
nombre→instancia."""

import copy

import numpy as np

from lab.experiments import SCENARIOS, run_once
from lab.features import appearance_features
from lab.language import WordGrounding
from lab.trackers import AlwaysNew, Oracle, ProbabilisticMemory


def _shrunk(key, n_episodes=2, ticks=60, **over):
    cfg = copy.deepcopy(SCENARIOS[key])
    cfg.n_episodes = n_episodes
    cfg.ticks_per_episode = ticks
    for k, v in over.items():
        setattr(cfg, k, v)
    return cfg


def test_s1_oracle_is_perfect():
    r = run_once("S1_simple", lambda s: Oracle(), seed=0,
                 cfg_override=_shrunk("S1_simple", 2, 60))
    assert r["f1_all"] == 1.0
    assert r["sel_precision"] == 1.0 and r["sel_recall"] == 1.0
    assert r["coverage"] == 1.0
    assert r["n_det_eval"] > 20


def test_s1_always_new_floor():
    r = run_once("S1_simple", lambda s: AlwaysNew(), seed=0,
                 cfg_override=_shrunk("S1_simple", 2, 60))
    assert r["sel_precision"] == 1.0          # nunca fusiona
    assert r["sel_recall"] < 0.15             # separa casi todo
    assert r["false_merge_rate"] == 0.0
    assert r["coverage"] == 1.0               # siempre responde (NEW)


def test_s1_probabilistic_runs_with_v2_metrics():
    r = run_once("S1_simple", lambda s: ProbabilisticMemory(seed=0), seed=0,
                 cfg_override=_shrunk("S1_simple", 2, 60))
    for k in ("coverage", "selective_accuracy", "selective_risk",
              "false_merge_rate", "false_sep_rate", "abstain_rate",
              "cpu_ms_per_dec", "pseudo_purity", "risk_coverage_curve",
              "training_audit"):
        assert k in r, k
    assert 0.0 <= r["coverage"] <= 1.0
    assert r["pseudo_purity"] is None or r["pseudo_purity"] > 0.5
    assert r["training_audit"]["n_augmentations"] == \
        r["training_audit"]["n_pos_pairs"]


def test_s6_language_runs_and_collects_queries():
    cfg = _shrunk("S6_language", 6, 100, query_episodes=(4, 5))
    r = run_once("S6_language", lambda s: Oracle(), seed=1, cfg_override=cfg)
    assert r.get("n_queries", 0) > 0
    assert r.get("lang_acc") is not None
    assert r.get("lang_coverage") is not None


def test_s7_forgetting_fields():
    cfg = _shrunk("S7_forgetting", 9, 40)
    r = run_once("S7_forgetting", lambda s: ProbabilisticMemory(seed=0),
                 seed=0, cfg_override=cfg)
    for k in ("f1_old_testA", "f1_old_testB", "forgetting",
              "persistence_cross"):
        assert k in r, k


def test_runner_rejects_leaking_frame():
    """El runner valida el contrato: un frame manipulado con 'correct'
    rompe la ejecución (defensa en tiempo de ejecución)."""
    import pytest
    from lab import contract
    frame = {"t_obs": 0.1, "episode": 0, "detections": [],
             "audibles": [], "queries": [{"words": ["x"], "correct": [0]}]}
    with pytest.raises(contract.ContractViolation):
        contract.validate_public_frame(frame)


def test_name_resolution_requires_instance_channel():
    """Mecanismo (determinista): con un doble en los mismos bins de
    propiedad, un nombre solo puede resolverse por el canal de
    instancia — el acoplamiento memoria-identidad ↔ lenguaje que mide
    S6."""
    g = WordGrounding()
    kato = _det_like((0.15, 0.25, 0.85))       # azulado
    lookalike = _det_like((0.15, 0.25, 0.85))  # mismos bins
    other = _det_like((0.85, 0.15, 0.12))      # rojizo
    for _ in range(12):
        g.counts_inst["kato"][7] += 1.0
        g.mass_inst["kato"] += 1.0
        g.counts_prop["kato"][(0, 0)] += 1.0
        g.mass_prop["kato"] += 1.0
    assert g._is_name_like("kato")
    dets = [kato, lookalike, other]
    feats = [appearance_features(d["patch"], 1.0) for d in dets]
    idx, info = g.resolve(["kato"], dets, feats, [11, 7, 12])
    assert idx == 1, "el nombre debe seguir a la identidad, no a la apariencia"
    # y una detección abstendida (None) no puede recibir el nombre
    idx2, _ = g.resolve(["kato"], dets, feats, [11, None, 12])
    assert idx2 != 1, "identidad no confirmada no puede resolver un nombre"


def _det_like(rgb):
    patch = np.zeros((8, 8, 3), dtype=np.uint8)
    patch[:, :] = np.array(rgb) * 255
    return {"patch": patch, "rel": np.array([1.0, 0.0]),
            "motion": np.zeros(2), "facing": np.zeros(2),
            "apparent_size": 1.0, "t_obs": 0.1}
