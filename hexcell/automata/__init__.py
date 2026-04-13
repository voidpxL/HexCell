"""Hexagonal cellular automata built on top of the HexCell map core."""

from .engine import HexCAEngine
from .rules import DiscretePropagationRule
from .state import CA_IDLE, CA_SEED, CA_ACTIVE, CA_DECAY, STATE_NAMES

__all__ = [
    "HexCAEngine",
    "DiscretePropagationRule",
    "CA_IDLE",
    "CA_SEED",
    "CA_ACTIVE",
    "CA_DECAY",
    "STATE_NAMES",
]
