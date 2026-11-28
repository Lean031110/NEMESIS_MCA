"""Pruebas NEGATIVAS de seguridad experimental.

Demuestran que las defensas FALLAN cuando se intenta introducir una
fuga: si alguien reintroduce 'correct' (o cualquier clave privada) en el
frame público, el validador y estos tests lo detectan. Es la prueba de
que la separación es estructural, no una convención de nombres.
"""

from __future__ import annotations

import copy

import numpy as np
import pytest

from lab import contract
from lab.world import EntitySpec, ScenarioConfig, World


def _frame():
    """Frame con al menos una detección y una consulta (para poder
    inyectar fugas en estructuras reales)."""
    entities = [
        EntitySpec(kind="object", base_rgb=(0.85, 0.15, 0.12),
                   pattern="dots", pattern_rgb=(0.2, 0.2, 0.2)),
        EntitySpec(kind="object", base_rgb=(0.15, 0.80, 0.20),
                   pattern="solid", pattern_rgb=(0.2, 0.2, 0.2)),
        EntitySpec(kind="object", base_rgb=(0.15, 0.25, 0.85),
                   pattern="stripes_h", pattern_rgb=(0.2, 0.2, 0.2)),
        EntitySpec(kind="object", base_rgb=(0.90, 0.85, 0.15),
                   pattern="ring", pattern_rgb=(0.2, 0.2, 0.2)),
        EntitySpec(kind="object", base_rgb=(0.5, 0.1, 0.6),
                   pattern="dots", pattern_rgb=(0.2, 0.2, 0.2)),
        EntitySpec(kind="object", base_rgb=(0.1, 0.5, 0.55),
                   pattern="solid", pattern_rgb=(0.2, 0.2, 0.2)),
        EntitySpec(kind="character", base_rgb=(0.15, 0.25, 0.85),
                   pattern="ring", pattern_rgb=(0.9, 0.9, 0.9),
                   speed=0.15, name="kato"),
    ]
    cfg = ScenarioConfig(name="neg", n_episodes=1, ticks_per_episode=120,
                         entities=entities, occluders=[],
                         names=("kato",), p_speak=0.0,
                         query_episodes=(0,), query_every=1)
    w = World(cfg, 1)
    for _ in range(120):
        out = w.tick()
        assert out is not None
        pub, priv = out
        if pub["detections"] and pub["queries"]:
            return pub, priv
    # si el mundo no produjo consultas (visibilidad), sintetizar una
    # estructura válida para los tests de inyección
    raise AssertionError("el mundo de prueba no produjo detecciones+queries")


def test_injected_correct_is_rejected():
    """La fuga exacta de la v1 ('correct' en la query) se rechaza."""
    pub, _ = _frame()
    leak = copy.deepcopy(pub)
    assert leak["queries"], "se requiere un frame con consultas"
    for q in leak["queries"]:
        q["correct"] = [0]
    with pytest.raises(contract.ContractViolation):
        contract.validate_public_frame(leak)


def test_injected_ground_truth_is_rejected():
    pub, _ = _frame()
    leak = copy.deepcopy(pub)
    leak["ground_truth"] = [0, 1]
    with pytest.raises(contract.ContractViolation):
        contract.validate_public_frame(leak)


def test_injected_true_entities_is_rejected():
    pub, _ = _frame()
    leak = copy.deepcopy(pub)
    leak["true_entities"] = [0, 1]
    with pytest.raises(contract.ContractViolation):
        contract.validate_public_frame(leak)


def test_injected_label_nested_in_detection_is_rejected():
    pub, _ = _frame()
    leak = copy.deepcopy(pub)
    if leak["detections"]:
        leak["detections"][0]["label"] = 3
    with pytest.raises(contract.ContractViolation):
        contract.validate_public_frame(leak)


def test_injected_answer_in_audible_is_rejected():
    pub, _ = _frame()
    leak = copy.deepcopy(pub)
    leak["audibles"].append({"words": ["kato"], "src_rel": np.zeros(2),
                             "t_obs": 0.1, "answer": 1})
    with pytest.raises(contract.ContractViolation):
        contract.validate_public_frame(leak)


def test_oracle_view_never_passes_as_public():
    """La vista con verdad (para ORACLE) no puede validarse como frame
    público de un agente normal."""
    pub, priv = _frame()
    view = contract.oracle_view(pub, priv)
    with pytest.raises(contract.ContractViolation):
        contract.validate_public_frame(view)
    # y la clave está en la lista negra
    assert contract.ORACLE_TRUTH_KEY in contract.PRIVATE_KEY_BLACKLIST


def test_clean_frame_passes():
    pub, _ = _frame()
    contract.validate_public_frame(pub)  # no lanza


def test_blacklist_covers_evaluator_vocabulary():
    """El vocabulario privado del evaluador está cubierto por la lista
    negra: cualquier intento de renombrar la fuga con sinónimos
    evidentes también se detecta."""
    for key in ("correct", "Correct", "CORRECT", "ground_truth",
                "true_ids", "answer", "solutions", "semantic_label",
                "real_class", "entity_id", "reward", "target_idx"):
        assert key.lower() in contract.PRIVATE_KEY_BLACKLIST, key
