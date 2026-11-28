"""Identity systems: 1 oracle (upper bound) + 7 comparison systems."""

from .active import ActiveIdentification
from .base import Decision, IdentitySystem
from .naive import AlwaysNew, GreedyMerge
from .oracle import Oracle
from .probabilistic import ProbabilisticMemory
from .spatiotemporal import SpatioTemporal
from .store import InstanceStore
from .threshold import HashKeyMatcher, StaticThreshold

__all__ = [
    "Decision", "IdentitySystem", "InstanceStore",
    "Oracle", "AlwaysNew", "GreedyMerge", "StaticThreshold",
    "HashKeyMatcher", "SpatioTemporal", "ProbabilisticMemory",
    "ActiveIdentification",
]
