"""Tests del mundo: determinismo, T-identidad (relabeling), esquema sin
fuga (queries SIN 'correct' — corregido), oclusión y mecánicas de
apariencia."""

from __future__ import annotations

import numpy as np
import pytest

from lab import contract
from lab.world import EntitySpec, ScenarioConfig, World


def _mini_cfg(**over):
    entities = [
        EntitySpec(kind="object", base_rgb=(0.85, 0.15, 0.12),
                   pattern="dots", pattern_rgb=(0.2, 0.2, 0.2)),
        EntitySpec(kind="object", base_rgb=(0.15, 0.80, 0.20),
                   pattern="stripes_h", pattern_rgb=(0.2, 0.2, 0.2)),
        EntitySpec(kind="character", base_rgb=(0.15, 0.25, 0.85),
                   pattern="ring", pattern_rgb=(0.9, 0.9, 0.9),
                   speed=0.15, turn_bias=0.05, wobble=0.1),
    ]
    cfg = ScenarioConfig(name="mini", n_episodes=2, ticks_per_episode=60,
                         entities=entities,
                         occluders=[(15.4, 4.0, 16.6, 12.0)], p_speak=0.1)
    for k, v in over.items():
        setattr(cfg, k, v)
    return cfg


def _stream(cfg, seed, n=None):
    w = World(cfg, seed)
    frames = []
    while True:
        out = w.tick()
        if out is None:
            break
        frames.append(out)
        if n and len(frames) >= n:
            break
    return frames


def test_determinism():
    a = _stream(_mini_cfg(), 7)
    b = _stream(_mini_cfg(), 7)
    assert len(a) == len(b)
    for (pa, _), (pb, _) in zip(a, b):
        assert pa["t_obs"] == pb["t_obs"]
        assert len(pa["detections"]) == len(pb["detections"])
        for da, db in zip(pa["detections"], pb["detections"]):
            assert np.array_equal(da["patch"], db["patch"])
            assert np.allclose(da["rel"], db["rel"])


def test_identity_relabeling_invariance():
    """T-identidad: cambiar SOLO las etiquetas verdaderas no cambia el
    flujo público."""
    a = _stream(_mini_cfg(), 3)
    w2 = World(_mini_cfg(), 3, id_offset=1)
    frames2 = []
    while True:
        out = w2.tick()
        if out is None:
            break
        frames2.append(out)
    assert len(a) == len(frames2)
    for (pa, _priva), (pb, _privb) in zip(a, frames2):
        assert len(pa["detections"]) == len(pb["detections"])
        for da, db in zip(pa["detections"], pb["detections"]):
            assert np.array_equal(da["patch"], db["patch"])
            assert np.allclose(da["rel"], db["rel"])


def test_public_schema_has_no_identity():
    """v2: el esquema de query NO incluye 'correct'. La fuga de la v1
    está prohibida por esquema y por validador."""
    ALLOWED_DET = {"patch", "rel", "motion", "facing", "apparent_size",
                   "t_obs"}
    ALLOWED_AUD = {"words", "src_rel", "t_obs"}
    ALLOWED_QUERY = {"words", "t_obs"}
    n_queries = 0
    for pub, _ in _stream(_mini_cfg(), 5, n=40):
        contract.validate_public_frame(pub)
        for d in pub["detections"]:
            assert set(d.keys()) == ALLOWED_DET
        for a in pub["audibles"]:
            assert set(a.keys()) == ALLOWED_AUD
        for q in pub["queries"]:
            assert set(q.keys()) == ALLOWED_QUERY
            n_queries += 1
    # el mini-mundo sin nombres no emite consultas; probamos con nombres
    cfg = _mini_cfg(query_episodes=(0, 1), query_every=10)
    cfg.entities.append(
        EntitySpec(kind="character", base_rgb=(0.9, 0.85, 0.15),
                   pattern="solid", pattern_rgb=(0.5, 0.5, 0.5),
                   speed=0.1, name="kato"))
    seen_query = False
    for pub, priv in _stream(cfg, 11):
        for q in pub["queries"]:
            assert set(q.keys()) == {"words", "t_obs"}
            seen_query = True
        assert len(pub["queries"]) == len(priv["query_correct"])
    assert seen_query, "deben emitirse consultas con query_episodes activo"


def test_query_answers_travel_private_channel():
    """Las respuestas correctas están SOLO en el canal privado, alineadas
    1:1 con las consultas públicas."""
    cfg = _mini_cfg(query_episodes=(0, 1), query_every=10)
    cfg.entities.append(
        EntitySpec(kind="character", base_rgb=(0.9, 0.85, 0.15),
                   pattern="solid", pattern_rgb=(0.5, 0.5, 0.5),
                   speed=0.1, name="kato"))
    cfg.entities.append(
        EntitySpec(kind="object", base_rgb=(0.15, 0.80, 0.20),
                   pattern="dots", pattern_rgb=(0.18, 0.18, 0.22)))
    total = 0
    for pub, priv in _stream(cfg, 2):
        for q, ans in zip(pub["queries"], priv["query_correct"]):
            assert "correct" not in q
            assert isinstance(ans, list) and ans
            for i in ans:
                assert 0 <= i < len(pub["detections"])
            total += 1
    assert total > 0


def test_utterance_words_in_vocab():
    cfg = _mini_cfg()
    vocab = {"roja", "verde", "azul", "amarilla", "copa", "caja"}
    cfg.entities.append(
        EntitySpec(kind="character", base_rgb=(0.9, 0.85, 0.15),
                   pattern="solid", pattern_rgb=(0.5, 0.5, 0.5),
                   speed=0.1, name="kato"))
    w = World(cfg, 11)
    seen_words = set()
    while True:
        out = w.tick()
        if out is None:
            break
        for a in out[0]["audibles"]:
            seen_words.update(a["words"])
    vocab |= {"kato"}
    assert seen_words.issubset(vocab), seen_words - vocab


def test_occlusion_hides_entities():
    from lab.world import segment_blocked
    occl = [(15.4, 10.0, 16.6, 22.0)]
    p = np.array([8.0, 16.0])
    q = np.array([25.0, 16.0])
    assert segment_blocked(p, q, occl)
    q2 = np.array([3.0, 16.0])
    assert not segment_blocked(p, q2, occl)
    q3 = np.array([25.0, 30.0])
    assert not segment_blocked(p, q3, occl)


def test_wear_changes_appearance():
    from lab.world import render_base_pattern
    spec = EntitySpec(kind="object", base_rgb=(0.8, 0.1, 0.1),
                      pattern="dots", pattern_rgb=(0.2, 0.2, 0.2))
    a = render_base_pattern(spec, 0, False)
    b = render_base_pattern(spec, 3, False)
    assert not np.allclose(a, b)


def test_twins_render_identically():
    twin = EntitySpec(kind="object", base_rgb=(0.15, 0.25, 0.85),
                      pattern="dots", pattern_rgb=(0.2, 0.2, 0.2))
    others = [EntitySpec(**{**twin.__dict__}) for _ in range(8)]
    cfg = ScenarioConfig(
        name="twins", n_episodes=8, ticks_per_episode=10,
        entities=others, occluders=[])
    frames = _stream(cfg, 4)
    diffs = []
    for pub, _ in frames:
        dets = pub["detections"]
        if len(dets) >= 2:
            a, b = dets[0]["patch"].astype(float), dets[1]["patch"].astype(float)
            diffs.append(np.abs(a - b).mean())
    assert len(diffs) >= 3, "expected some frames with two twins visible"
    assert np.mean(diffs) < 40.0   # solo ruido de observación
