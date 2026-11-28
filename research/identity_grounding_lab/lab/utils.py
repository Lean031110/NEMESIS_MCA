"""Shared utilities: deterministic RNG handling, running statistics,
bootstrap confidence intervals and hashing helpers."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field

import numpy as np


def make_rng(seed: int) -> np.random.Generator:
    """Deterministic PCG64 generator. All randomness in the lab flows through
    generators created by this function, so every run is reproducible."""
    return np.random.default_rng(np.random.PCG64(seed))


def stable_seed(*parts) -> int:
    """Derive a 63-bit seed from named parts (deterministic across runs)."""
    h = hashlib.sha256("|".join(str(p) for p in parts).encode("utf-8")).hexdigest()
    return int(h[:15], 16)


class RunningStats:
    """Welford running mean/std for online z-normalisation of features."""

    def __init__(self, dim: int):
        self.dim = dim
        self.n = 0
        self.mean = np.zeros(dim)
        self.m2 = np.ones(dim)

    def update(self, x: np.ndarray) -> None:
        self.n += 1
        delta = x - self.mean
        self.mean += delta / self.n
        self.m2 += delta * (x - self.mean)

    @property
    def std(self) -> np.ndarray:
        # floor prevents near-constant dimensions from amplifying noise:
        # features live in [0, 1.5], so 0.05 bounds the amplification at 30x
        return np.maximum(np.sqrt(np.maximum(self.m2 / max(self.n, 1), 0.0)),
                          0.05)

    def z(self, x: np.ndarray) -> np.ndarray:
        if self.n < 2:
            return np.zeros_like(x)
        return (x - self.mean) / self.std


def bootstrap_ci(values, stat=np.mean, n_boot: int = 2000, alpha: float = 0.05,
                 rng: np.random.Generator | None = None) -> tuple[float, float, float]:
    """Percentile bootstrap CI. Returns (stat, lo, hi)."""
    arr = np.asarray(values, dtype=float)
    if len(arr) == 0:
        return (float("nan"), float("nan"), float("nan"))
    rng = rng or make_rng(0)
    idx = rng.integers(0, len(arr), size=(n_boot, len(arr)))
    samples = stat(arr[idx], axis=1)
    return (float(stat(arr)), float(np.quantile(samples, alpha / 2)),
            float(np.quantile(samples, 1 - alpha / 2)))


def paired_diff_ci(a, b, n_boot: int = 2000, alpha: float = 0.05,
                   rng: np.random.Generator | None = None):
    """Bootstrap CI for mean(a - b) over paired per-seed values."""
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    assert len(a) == len(b)
    return bootstrap_ci(a - b, np.mean, n_boot, alpha, rng)


def sha256_of_stream(stream) -> str:
    """Serialize a stream (list of dicts) deterministically and hash it.
    Used by the no-leak identity test: two worlds that differ only in hidden
    ground-truth labels must produce the same hash."""
    blob = json.dumps(stream, sort_keys=True, default=_json_default).encode("utf-8")
    return hashlib.sha256(blob).hexdigest()


def _json_default(o):
    if isinstance(o, (np.ndarray,)):
        return np.asarray(o).round(6).tolist()
    if isinstance(o, (np.floating,)):
        return float(o)
    if isinstance(o, (np.integer,)):
        return int(o)
    if isinstance(o, (np.bool_,)):
        return bool(o)
    raise TypeError(f"unserializable: {type(o)}")


@dataclass
class FrameRecord:
    """Evaluation-side log of a single run. Ground truth is stored here and
    never passed to the identity systems."""
    tick: int
    t_obs: float
    episode: int
    # per detection: ground-truth entity index (evaluation only)
    true_entities: list
    # per detection: system decision (instance id, action, posterior)
    decisions: list
    # action requested by the system this tick (if any)
    action: dict | None = None
    # language queries this tick: (words, correct_set, answered_idx_or_None)
    queries: list = field(default_factory=list)


def softmax(x: np.ndarray) -> np.ndarray:
    e = np.exp(x - np.max(x))
    return e / e.sum()
