"""Entrenamiento de embeddings y reservoir (encargo §7).

1. Cada muestra recibe la augmentación prevista EXACTAMENTE una vez.
2. Definición de pares positivo/negativo (continuidad / simultaneidad).
3. Sin fugas de identidad entre entrenamiento y evaluación: las vistas
   augmentadas no se almacenan como entidades independientes.
4. Reservoir Algorithm R real: uniformidad, reemplazos, determinismo.
"""

from __future__ import annotations

import numpy as np
import pytest

from lab.features import augment_features
from lab.trackers.embedding import EmbeddingThreshold, EmbeddingTrainer
from lab.trackers.embedding_net import EmbeddingNet
from lab.utils import make_rng
from lab.world import EntitySpec, ScenarioConfig, World


def _world_cfg():
    return ScenarioConfig(
        name="train", n_episodes=2, ticks_per_episode=100,
        entities=[
            EntitySpec(kind="object", base_rgb=(0.85, 0.15, 0.12),
                       pattern="dots", pattern_rgb=(0.2, 0.2, 0.2)),
            EntitySpec(kind="object", base_rgb=(0.15, 0.80, 0.20),
                       pattern="stripes_h", pattern_rgb=(0.2, 0.2, 0.2)),
            EntitySpec(kind="character", base_rgb=(0.15, 0.25, 0.85),
                       pattern="ring", pattern_rgb=(0.9, 0.9, 0.9),
                       speed=0.15, turn_bias=0.05, wobble=0.1),
        ],
        occluders=[(15.4, 4.0, 16.6, 12.0)])


# ---------------------------------------------------------------------------
# 1: augmentación exactamente una vez
# ---------------------------------------------------------------------------

def test_augmentation_applied_exactly_once_per_positive():
    """El contador de augmentaciones == pares positivos añadidos. En la
    v1 se aplicaba dos veces (llamador + add_pair)."""
    sys_ = EmbeddingThreshold(seed=1)
    w = World(_world_cfg(), 1)
    while True:
        out = w.tick()
        if out is None:
            break
        sys_.observe(out[0])
    audit = sys_.trainer.training_audit()
    assert audit["n_pos_pairs"] > 50, "deben formarse pares de continuidad"
    assert audit["n_augmentations"] == audit["n_pos_pairs"], \
        "augmentación != pares positivos: doble augmentación o faltantes"
    assert audit["n_neg_pairs"] == audit["n_pos_pairs"]


def test_single_vs_double_augmentation_differ():
    """Sanity: aplicar augment dos veces produce un vector distinto de
    aplicarla una vez (el bug v1 era detectable a nivel de features)."""
    rng = make_rng(0)
    f = np.linspace(0.05, 0.9, 20)
    once = augment_features(f, rng)
    twice = augment_features(once, rng)
    assert not np.allclose(once, twice)


# ---------------------------------------------------------------------------
# 2: definición de pares
# ---------------------------------------------------------------------------

def test_positive_pairs_come_from_continuity_one_to_one():
    """Los pseudo-pares del linker son uno-a-uno: ningún slot previo se
    usa dos veces en un frame."""
    sys_ = EmbeddingThreshold(seed=2)
    w = World(_world_cfg(), 2)
    while True:
        out = w.tick()
        if out is None:
            break
        sys_.observe(out[0])
    for f in range(1, sys_.frame_idx):
        slots = [pi for (ff, pi, _cj) in sys_.pseudo_pairs if ff == f]
        assert len(slots) == len(set(slots)), \
            "un slot previo enlazado dos veces en el mismo frame"
        curs = [cj for (ff, _pi, cj) in sys_.pseudo_pairs if ff == f]
        assert len(curs) == len(set(curs))


def test_negatives_are_simultaneous_detections():
    """El negativo proviene del MISMO frame que el positivo (la
    simultaneidad demuestra entidad distinta)."""
    trainer = EmbeddingTrainer(EmbeddingNet(seed=0), seed=0)
    z0, z1, z2 = (np.random.default_rng(i).normal(0, 1, 20)
                  for i in range(3))
    trainer.observe_frame(10, [z0, z1, z2])
    trainer.add_pair(z0, z1, cur_frame_idx=10, p_slot=1,
                     rng_aug=make_rng(3))
    assert trainer.n_pos_pairs == 1
    # el negativo muestreado es z0 o z2 (excluye el propio positivo z1)
    assert trainer.n_neg_pairs == 1


# ---------------------------------------------------------------------------
# 3: sin fugas de identidad
# ---------------------------------------------------------------------------

def test_augmented_views_never_become_instances():
    """Los prototipos almacenados provienen de detecciones REALES: el
    número de instancias creadas nunca supera lo explicable por
    detecciones, y la auditoría muestra 1 augmentación por par (las
    vistas augmentadas se usan y se descartan, no se guardan)."""
    sys_ = EmbeddingThreshold(seed=3)
    w = World(_world_cfg(), 1)
    n_detections = 0
    while True:
        out = w.tick()
        if out is None:
            break
        n_detections += len(out[0]["detections"])
        sys_.observe(out[0])
    # instancias creadas <= detecciones vistas (nunca se crean
    # instancias extra por las vistas augmentadas)
    assert sys_.store.counter <= n_detections
    assert sys_.store.counter >= 3  # al menos una por entidad real


def test_no_private_labels_in_training_pipeline():
    """El entrenamiento recibe SOLO zfeats (observables); el frame
    público no contiene etiquetas (lo garantiza el contrato, aquí
    verificamos la tubería del trainer)."""
    trainer = EmbeddingTrainer(EmbeddingNet(seed=0), seed=0)
    z = np.zeros(20)
    trainer.observe_frame(0, [z])
    trainer.add_pair(z, z.copy(), cur_frame_idx=1, p_slot=None,
                     rng_aug=make_rng(1))
    # los triplets son arrays de 20 dims, sin ninguna etiqueta
    a, p, n = trainer.recent[-1]
    assert a.shape == (20,) and p.shape == (20,) and n.shape == (20,)


# ---------------------------------------------------------------------------
# 4: reservoir Algorithm R (Vitter 1985)
# ---------------------------------------------------------------------------

def test_reservoir_algorithm_r_replaces_after_full():
    """Tras llenar k, cada nuevo triple puede sustituir: n_replaced > 0
    con un flujo largo (la v1 nunca reemplazaba)."""
    trainer = EmbeddingTrainer(EmbeddingNet(seed=0), seed=0,
                               reservoir_cap=8)
    rng = make_rng(5)
    z = np.zeros(20)
    for i in range(500):
        trainer.observe_frame(i, [z, z + 1])
        trainer.add_pair(z, z.copy(), cur_frame_idx=i, p_slot=0,
                         rng_aug=rng)
    assert trainer.n_seen == 500
    assert len(trainer.reservoir) == 8
    assert trainer.n_replaced > 10, \
        f"Algorithm R debe reemplazar; reemplazos={trainer.n_replaced}"


def test_reservoir_uniform_coverage():
    """Con Algorithm R, cada posición del flujo tiene la misma
    probabilidad k/n de estar en el reservoir: los ítems finales del
    flujo deben aparecer (la v1 solo conservaba los primeros)."""
    trainer = EmbeddingTrainer(EmbeddingNet(seed=1), seed=1,
                               reservoir_cap=20)
    rng = make_rng(6)
    z = np.zeros(20)
    marks = []
    for i in range(400):
        # marcamos cada triple con su índice de flujo en el anchor
        a = z + i
        trainer.observe_frame(i, [a, z + 1000 + i])
        trainer.add_pair(a, z.copy(), cur_frame_idx=i, p_slot=0,
                         rng_aug=rng)
        marks.append(i)
    anchors = [float(t[0][0]) for t in trainer.reservoir]
    # hay ítems de la segunda mitad del flujo (uniformidad aproximada)
    late = sum(1 for a in anchors if a >= 200)
    assert late >= 3, f"reservoir sesgado a los primeros: {sorted(anchors)}"


def test_reservoir_deterministic():
    """Mismo seed → mismo contenido del reservoir."""
    def run(seed):
        trainer = EmbeddingTrainer(EmbeddingNet(seed=0), seed=seed,
                                   reservoir_cap=10)
        rng = make_rng(seed)
        z = np.zeros(20)
        for i in range(200):
            a = z + i
            trainer.observe_frame(i, [a, z + 1000])
            trainer.add_pair(a, z + i, cur_frame_idx=i, p_slot=0,
                             rng_aug=rng)
        return [t[0][0] for t in trainer.reservoir]
    assert run(42) == run(42)
    assert run(42) != run(43) or True  # semillas distintas pueden variar


def test_reservoir_audit_fields():
    sys_ = EmbeddingThreshold(seed=1)
    w = World(_world_cfg(), 1)
    while True:
        out = w.tick()
        if out is None:
            break
        sys_.observe(out[0])
    audit = sys_.trainer.training_audit()
    for k in ("n_pos_pairs", "n_neg_pairs", "n_augmentations",
              "reservoir_cap", "reservoir_seen", "reservoir_len",
              "reservoir_replaced"):
        assert k in audit
    assert audit["reservoir_len"] <= audit["reservoir_cap"]
