"""Rules for discrete cellular automata on a hex grid."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass

from hexcell.core.coords import HexCoord

from .state import CA_ACTIVE, CA_DECAY, CA_IDLE, CA_SEED


@dataclass(slots=True)
class RuleContext:
    step_index: int


@dataclass(slots=True)
class DiscretePropagationRule:
    """A simple four-state propagation rule used for phase-one validation."""

    activation_threshold: int = 2

    def next_state(
        self,
        coord: HexCoord,
        current_state: int,
        neighbor_states: list[int],
        context: RuleContext,
    ) -> int:
        del coord
        del context
        counts = Counter(neighbor_states)
        active_count = counts[CA_ACTIVE]

        if current_state == CA_IDLE:
            return CA_SEED if active_count >= self.activation_threshold else CA_IDLE
        if current_state == CA_SEED:
            return CA_ACTIVE
        if current_state == CA_ACTIVE:
            return CA_DECAY
        if current_state == CA_DECAY:
            return CA_IDLE
        raise ValueError(f"unsupported CA state: {current_state}")
