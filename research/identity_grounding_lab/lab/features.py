"""Feature extraction.

`appearance_features` compresses an 8x8x3 patch (+ apparent size) into a
20-dimensional vector that mirrors the spirit of the project's 24-dim
`PerceptFrame` (ARCHITECTURE §4.3): only sensory magnitudes, no categories.

`gait_features` summarises the recent motion history of an instance into a
3-dimensional behavioural signature (mean speed, speed variability, mean
turn) — observable from the motion vectors, never labelled.
"""

from __future__ import annotations

import numpy as np

APPEARANCE_DIM = 20
COLOR_ANCHORS = np.array([
    [0.85, 0.15, 0.12],   # roja
    [0.15, 0.80, 0.20],   # verde
    [0.15, 0.25, 0.85],   # azul
    [0.90, 0.85, 0.15],   # amarilla
])


def appearance_features(patch_u8: np.ndarray, apparent_size: float) -> np.ndarray:
    """patch uint8 (8,8,3) -> 20-d float vector in [0,1]-ish units."""
    x = patch_u8.astype(np.float64) / 255.0
    mean_rgb = x.reshape(-1, 3).mean(axis=0)                    # 3
    std_rgb = x.reshape(-1, 3).std(axis=0)                      # 3
    gray = x @ np.array([0.299, 0.587, 0.114])
    eh = float(np.abs(np.diff(gray, axis=0)).mean())            # 1
    ev = float(np.abs(np.diff(gray, axis=1)).mean())            # 1
    mx, mn = gray.max(), gray.min()
    sat = float(np.mean(gray - x.min(axis=2))) if gray.size else 0.0
    lum = float(gray.mean())                                    # 1
    lum_std = float(gray.std())                                 # 1
    hist = [
        float((x[:, :, 0] < 0.5).mean()), float((x[:, :, 0] >= 0.5).mean()),
        float((x[:, :, 1] < 0.5).mean()), float((x[:, :, 1] >= 0.5).mean()),
        float((x[:, :, 2] < 0.5).mean()), float((x[:, :, 2] >= 0.5).mean()),
    ]                                                           # 6
    top_bot = float(gray[:4].mean() - gray[4:].mean())          # 1 accessory
    left_right = float(gray[:, :4].mean() - gray[:, 4:].mean()) # 1
    f = np.array([*mean_rgb, *std_rgb, eh, ev, sat, lum, lum_std, *hist,
                  top_bot, left_right, float(apparent_size)], dtype=np.float64)
    assert f.shape == (APPEARANCE_DIM,), f.shape
    return np.clip(f, 0.0, 1.5)


def color_bin(feat: np.ndarray) -> int:
    """Discretise colour into one of 4 anchor bins (programmed prior used by
    the language module; the mapping word<->bin is learned, not given)."""
    mean_rgb = feat[:3]
    return int(np.argmin(np.sum((COLOR_ANCHORS - mean_rgb) ** 2, axis=1)))


def pattern_bin(feat: np.ndarray) -> int:
    """Discretise pattern family: 0 solid-ish, 1 striped, 2 dotted/other.
    Programmed prior over edge statistics; the word mapping is learned."""
    eh, ev = feat[6], feat[7]
    if max(eh, ev) < 0.06:
        return 0
    if abs(eh - ev) > 0.03:
        return 1
    return 2


class GaitStats:
    """Running behavioural signature from observed motion and facing."""

    def __init__(self):
        self.speeds: list[float] = []
        self.turns: list[float] = []
        self._last_facing: np.ndarray | None = None

    def update(self, motion: np.ndarray, facing: np.ndarray) -> None:
        self.speeds.append(float(np.linalg.norm(motion)))
        n = float(np.linalg.norm(facing))
        if n > 0.5 and self._last_facing is not None:
            c = float(np.clip(np.dot(facing / n, self._last_facing), -1, 1))
            self.turns.append(float(np.arccos(c)))
        if n > 0.5:
            self._last_facing = facing / n
        if len(self.speeds) > 32:
            self.speeds.pop(0)
        if len(self.turns) > 32:
            self.turns.pop(0)

    def features(self) -> np.ndarray:
        """(mean speed, speed std, mean |turn|) — zero until 4 samples."""
        if len(self.speeds) < 4:
            return np.zeros(3)
        s = np.array(self.speeds)
        t = np.abs(self.turns[-31:]) if self.turns else np.zeros(1)
        return np.array([s.mean(), s.std(), t.mean()])

    @property
    def ready(self) -> bool:
        return len(self.speeds) >= 4


def augment_features(f: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    """Self-supervised augmentation for contrastive training: channel gain
    jitter + gaussian noise. Applied to features, declared as a prior."""
    g = 1.0 + rng.normal(0, 0.03, 3)
    out = f.copy()
    out[0:3] = np.clip(out[0:3] * g, 0, 1.5)
    out[9] = np.clip(out[9] * g.mean(), 0, 1.5)
    out[3:6] = np.clip(out[3:6] * (1.0 + rng.normal(0, 0.03)), 0, 1)
    return out + rng.normal(0, 0.008, out.shape)
