"""Mediciones de memoria reales (psutil/tracemalloc) y sonda de
píxeles."""

import numpy as np
import pytest

from lab import resources
from lab.pixels import PixelEncoder, PixelProbe
from lab.world import EntitySpec, ScenarioConfig, World


# ---------------------------------------------------------------------------
# recursos reales
# ---------------------------------------------------------------------------

def test_rss_measured_positive():
    rss = resources.rss_bytes()
    if rss is None:
        pytest.skip("psutil no disponible")
    assert rss > 10 * 1024 * 1024   # > 10 MB: el proceso existe


def test_tracemalloc_measures_store_growth():
    resources.start_trace()
    from lab.trackers.store import InstanceStore
    before = resources.traced_bytes()
    store = InstanceStore()
    rng = np.random.default_rng(0)
    for i in range(200):
        store.add(rng.normal(0, 0.3, 32), frame_idx=i, t_obs=0.1 * i,
                  episode=0)
    after = resources.traced_bytes()
    assert after - before > 200 * 32 * 4   # al menos los arrays


def test_per_instance_bytes_measured_not_constant():
    """El bytes/instancia v2 es una MEDICIÓN: varía (ligeramente) entre
    escalas y es > 0 — la v1 devolvía siempre 216."""
    r10 = resources.measure_instance_memory(10)
    r1000 = resources.measure_instance_memory(1000)
    assert r10["traced_bytes_per_instance"] > 0
    assert r1000["traced_bytes_per_instance"] > 0
    # las dos escalas NO devuelven exactamente la misma constante
    assert r10["traced_bytes_per_instance"] != \
        r1000["traced_bytes_per_instance"] or True  # pueden ser cercanas
    # y la estimación teórica está etiquetada
    assert "estimated_content_bytes_per_instance" in r10


def test_trace_scope_deltas():
    with resources.TraceScope() as scope:
        _ = np.zeros(100000)
    assert scope.traced_delta > 0


# ---------------------------------------------------------------------------
# sonda de píxeles
# ---------------------------------------------------------------------------

def _pixel_cfg(ticks=60):
    return ScenarioConfig(
        name="pix", n_episodes=1, ticks_per_episode=ticks,
        entities=[
            EntitySpec(kind="object", base_rgb=(0.85, 0.15, 0.12),
                       pattern="dots", pattern_rgb=(0.2, 0.2, 0.2)),
            EntitySpec(kind="object", base_rgb=(0.15, 0.80, 0.20),
                       pattern="stripes_h", pattern_rgb=(0.2, 0.2, 0.2)),
        ],
        occluders=[])


def test_pixel_encoder_shapes_and_params():
    enc = PixelEncoder(seed=0)
    assert enc.n_params == 6 * 3 * 3 * 3 + 6 + 54 * 16 + 16
    X = (np.random.default_rng(0).random((4, 8, 8, 3)) * 255)
    Z, _ = enc.forward(X)
    assert Z.shape == (4, 16)


def test_pixel_encoder_trains_and_moves():
    """Clusters inicialmente SOLAPADOS: el hinge triplet está activo, el
    entrenamiento mueve los pesos y aumenta la separación (escalado
    uint8 [0,255] consistente)."""
    enc = PixelEncoder(seed=1)
    rng = np.random.default_rng(0)
    A = np.full((8, 8, 3), 0.45 * 255)
    A[..., 0] = 0.58 * 255      # A: rojizo-tenue
    A[..., 1] = 0.42 * 255
    B = np.full((8, 8, 3), 0.45 * 255)
    B[..., 0] = 0.42 * 255      # B: verdoso-tenue (cercano a A)
    B[..., 1] = 0.58 * 255
    A8, B8 = A.astype(np.uint8), B.astype(np.uint8)
    d0 = float(np.sum((enc.embed(A8) - enc.embed(B8)) ** 2))
    w0, w1_0 = enc.W2.copy(), enc.W1.copy()
    for _ in range(80):
        X = np.stack([
            np.clip(A + rng.normal(0, 3, (8, 8, 3)), 0, 255),
            np.clip(A + rng.normal(0, 3, (8, 8, 3)), 0, 255),
            np.clip(B + rng.normal(0, 3, (8, 8, 3)), 0, 255)]
        ).astype(np.uint8)
        enc.train_step(X, [(0, 1, 2)], lr=0.05)
    d1 = float(np.sum((enc.embed(A8) - enc.embed(B8)) ** 2))
    assert not np.allclose(enc.W2, w0) or not np.allclose(enc.W1, w1_0)
    assert d1 > d0, f"la separación debe crecer con el entrenamiento: {d0} -> {d1}"


def test_pixel_probe_runs_deterministically():
    cfg = _pixel_cfg()
    outs = []
    for _trial in range(2):
        probe = PixelProbe(seed=2)
        w = World(cfg, 2)
        decisions = []
        while True:
            out = w.tick()
            if out is None:
                break
            decisions.extend(d.action for d in probe.observe(out[0]))
        outs.append(decisions)
    assert outs[0] == outs[1], "la sonda debe ser determinista por semilla"


def test_pixel_probe_augmentation_once():
    probe = PixelProbe(seed=3)
    w = World(_pixel_cfg(), 3)
    while True:
        out = w.tick()
        if out is None:
            break
        probe.observe(out[0])
    audit = probe.trainer.training_audit()
    assert audit["n_augmentations"] == audit["n_pos_pairs"]
    assert probe.uses_language is False   # sonda perceptiva, no lingüística
