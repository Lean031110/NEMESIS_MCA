"""Instance memory shared by the comparison systems (generic vector store
with optional spatiotemporal and gait state)."""

from __future__ import annotations

from collections import deque

import numpy as np

from ..features import GaitStats


class Instance:
    def __init__(self, iid: int, proto: np.ndarray, frame_idx: int, t_obs: float,
                 episode: int):
        self.iid = iid
        self.proto = proto.copy()
        self.history = deque([proto.copy()], maxlen=8)
        self.pos: np.ndarray | None = None      # egocentric -> world estimate
        self.vel = np.zeros(2)
        self.has_pos = False
        self.gait = GaitStats()
        self.last_frame = frame_idx
        self.last_t_obs = t_obs
        self.episode_last_seen = episode
        self.n_obs = 1
        self.born_frame = frame_idx

    def update(self, proto: np.ndarray) -> None:
        self.history.append(proto.copy())
        self.proto = np.mean(list(self.history), axis=0)


class InstanceStore:
    def __init__(self, capacity: int | None = None):
        self.instances: dict[int, Instance] = {}
        self.counter = 0
        self.capacity = capacity
        self._evicted = 0

    def add(self, proto, frame_idx, t_obs, episode) -> Instance:
        if (self.capacity is not None and len(self.instances) >= self.capacity
                and self.instances):
            # LRU eviction
            oldest = min(self.instances.values(), key=lambda i: i.last_frame)
            del self.instances[oldest.iid]
            self._evicted += 1
        iid = self.counter
        self.counter += 1
        inst = Instance(iid, proto, frame_idx, t_obs, episode)
        self.instances[iid] = inst
        return inst

    def proto_matrix(self) -> tuple[np.ndarray, list[int]]:
        ids = list(self.instances.keys())
        if not ids:
            return np.zeros((0, 0)), []
        m = np.stack([self.instances[i].proto for i in ids])
        return m, ids

    def __len__(self):
        return len(self.instances)
