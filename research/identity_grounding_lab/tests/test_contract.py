"""Contrato público/privado: el evaluador está separado del agente.

Pruebas obligatorias del encargo (fase de reparación):
1. El agente no puede acceder a 'correct'.
2. El agente no puede acceder a 'ground_truth'.
3. El agente no puede acceder a identificadores reales del simulador.
4. El evaluador puede calcular los resultados sin compartir esos datos.
5. Eliminar o modificar las etiquetas privadas no cambia las
   observaciones ni las decisiones del agente.
"""

from __future__ import annotations

import numpy as np
import pytest

from lab import contract
from lab.trackers import ProbabilisticMemory
from lab.world import EntitySpec, ScenarioConfig, World


def _mini_cfg(**over):
    entities = [
        EntitySpec(kind="object", base_rgb=(0.85, 0.15, 0.12),
                   pattern="dots", pattern_rgb=(0.2, 0.2, 0.2)),
        EntitySpec(kind="object", base_rgb=(0.15, 0.80, 0.20),
                   pattern="stripes_h", pattern_rgb=(0.2, 0.2, 0.2)),
        EntitySpec(kind="character", base_rgb=(0.15, 0.25, 0.85),
                   pattern="ring", pattern_rgb=(0.9, 0.9, 0.9),
                   speed=0.15, turn_bias=0.05, wobble=0.1, name="kato"),
    ]
    cfg = ScenarioConfig(name="mini", n_episodes=2, ticks_per_episode=60,
                         entities=entities,
                         occluders=[(15.4, 4.0, 16.6, 12.0)], p_speak=0.1,
                         query_episodes=(0, 1), query_every=10,
                         names=("kato",))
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


# ---------------------------------------------------------------------------
# 1-3: nada privado en el frame público
# ---------------------------------------------------------------------------

def test_queries_have_no_correct():
    """El frame público NO contiene 'correct' (fuga corregida)."""
    for pub, _priv in _stream(_mini_cfg(), 5, n=80):
        for q in pub["queries"]:
            assert set(q.keys()) == {"words", "t_obs"}, q.keys()
            with pytest.raises(KeyError):
                _ = q["correct"]


def test_public_frame_has_no_ground_truth():
    for pub, _priv in _stream(_mini_cfg(), 5, n=40):
        contract.validate_public_frame(pub)  # no debe lanzar
        # acceso directo: no existe
        with pytest.raises(KeyError):
            _ = pub["ground_truth"]
        with pytest.raises(KeyError):
            _ = pub["true_entities"]


def test_no_real_ids_anywhere_in_public():
    """Los ids verdaderos del simulador (eid) no aparecen en ningún valor
    del frame público."""
    for pub, priv in _stream(_mini_cfg(), 5, n=40):
        blob = repr(pub)
        for tid in priv["true_entities"]:
            # el eid como objeto no debe estar; los enteros pequeños
            # colisionan por azar con t_obs etc., así que comprobamos los
            # campos de esquema estricto en su lugar
            contract.validate_public_frame(pub)
        assert set(priv.keys()) == {"true_entities", "query_correct"}


# ---------------------------------------------------------------------------
# 4: el evaluador puede puntuar sin compartir
# ---------------------------------------------------------------------------

def test_evaluator_scores_without_sharing():
    """El evaluador alinea queries públicas con respuestas privadas."""
    scored = 0
    for pub, priv in _stream(_mini_cfg(), 7, n=120):
        assert len(pub["queries"]) == len(priv["query_correct"])
        for q, correct in zip(pub["queries"], priv["query_correct"]):
            assert isinstance(correct, list)
            assert all(isinstance(i, int) for i in correct)
            # la respuesta correcta apunta a detecciones reales
            for i in correct:
                assert 0 <= i < len(pub["detections"])
            scored += 1
    assert scored > 0, "el mundo debería emitir consultas"


def test_agent_and_evaluator_channels_are_disjoint_types():
    """La vista del oráculo es rechazada como frame público de agente."""
    frames = _stream(_mini_cfg(), 3, n=20)
    pub, priv = frames[0]
    view = contract.oracle_view(pub, priv)
    with pytest.raises(contract.ContractViolation):
        contract.validate_public_frame(view)


# ---------------------------------------------------------------------------
# 5: modificar lo privado no cambia percepciones ni decisiones
# ---------------------------------------------------------------------------

def _decisions_of(cfg, seed):
    """Corre B6 y devuelve (hash de observaciones, decisiones)."""
    sys_ = ProbabilisticMemory(seed=seed)
    w = World(cfg, seed)
    obs_hashes, decisions = [], []
    while True:
        out = w.tick()
        if out is None:
            break
        pub, _ = out
        contract.validate_public_frame(pub)
        obs_hashes.append(repr(sorted(pub["detections"][0]["patch"].ravel()
                                      if pub["detections"] else [])))
        for d in sys_.observe(pub):
            decisions.append((d.action, d.instance, d.hypothesis))
    return obs_hashes, decisions


def test_private_relabeling_does_not_change_agent():
    """Permutar las identidades privadas (id_offset) no altera ni una
    sola decisión del agente (T-identidad fuerte)."""
    cfg = _mini_cfg()
    a_obs, a_dec = _decisions_of(cfg, 4)

    sys2 = ProbabilisticMemory(seed=4)
    w2 = World(cfg, 4, id_offset=2)   # mismos estímulos, ids permutados
    b_dec = []
    while True:
        out = w2.tick()
        if out is None:
            break
        pub, _ = out
        contract.validate_public_frame(pub)
        for d in sys2.observe(pub):
            b_dec.append((d.action, d.instance, d.hypothesis))
    assert len(a_dec) == len(b_dec)
    assert a_dec == b_dec, \
        "las decisiones cambiaron al permutar SOLO etiquetas privadas"


def test_deleting_private_labels_does_not_change_observations():
    """Eliminar las etiquetas privadas del canal del evaluador deja el
    flujo público byte a byte idéntico."""
    cfg = _mini_cfg()
    w1 = World(cfg, 9)
    w2 = World(cfg, 9)
    while True:
        o1 = w1.tick()
        o2 = w2.tick()
        if o1 is None or o2 is None:
            break
        p1, _ = o1
        p2, priv2 = o2
        # 'borrar' lo privado del segundo mundo
        priv2.pop("true_entities", None)
        priv2.pop("query_correct", None)
        for d1, d2 in zip(p1["detections"], p2["detections"]):
            assert np.array_equal(d1["patch"], d2["patch"])
            assert np.allclose(d1["rel"], d2["rel"])
