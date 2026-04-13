"""Hexagonal cellular automata built on top of the HexCell map core."""

from .engine import HexCAEngine
from .rules import BaseCARule, CyclicDominanceRule, DiscretePropagationRule, default_rule_set
from .state import CA_IDLE, CA_SEED, CA_ACTIVE, CA_DECAY, STATE_NAMES

__all__ = [
    "HexCAEngine",
    "BaseCARule",
    "DiscretePropagationRule",
    "CyclicDominanceRule",
    "default_rule_set",
    "CA_IDLE",
    "CA_SEED",
    "CA_ACTIVE",
    "CA_DECAY",
    "STATE_NAMES",
]
