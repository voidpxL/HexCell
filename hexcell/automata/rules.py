"""Rules for discrete cellular automata on a hex grid."""

from __future__ import annotations

from abc import ABC, abstractmethod
from collections import Counter
from dataclasses import dataclass

from hexcell.core.coords import HexCoord

from .state import CA_ACTIVE, CA_DECAY, CA_IDLE, CA_SEED


@dataclass(slots=True)
class RuleContext:
    step_index: int


class BaseCARule(ABC):
    """Base interface for discrete CA rules."""

    name: str = "base"

    @abstractmethod
    def next_state(
        self,
        coord: HexCoord,
        current_state: int,
        neighbor_states: list[int],
        context: RuleContext,
    ) -> int:
        """Return the next state for a cell."""

    def describe(self) -> str:
        return self.name

    def parameter_items(self) -> dict[str, int | float | str | bool]:
        return {}

    def adjust_primary_parameter(self, delta: int) -> bool:
        return False


@dataclass(slots=True)
class DiscretePropagationRule(BaseCARule):
    """A simple four-state propagation rule used for phase-one validation."""

    activation_threshold: int = 2
    name: str = "propagation"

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

    def describe(self) -> str:
        return "idle cells ignite into seed when active neighbors reach threshold"

    def parameter_items(self) -> dict[str, int | float | str | bool]:
        return {"activation_threshold": self.activation_threshold}

    def adjust_primary_parameter(self, delta: int) -> bool:
        self.activation_threshold = max(0, self.activation_threshold + delta)
        return True


@dataclass(slots=True)
class CyclicDominanceRule(BaseCARule):
    """Advance to the next state when enough neighbors are already there."""

    domination_threshold: int = 2
    name: str = "cyclic_dominance"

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
        target_state = (current_state + 1) % 4
        return target_state if counts[target_state] >= self.domination_threshold else current_state

    def describe(self) -> str:
        return "cells advance around idle->seed->active->decay when next-state neighbors dominate"

    def parameter_items(self) -> dict[str, int | float | str | bool]:
        return {"domination_threshold": self.domination_threshold}

    def adjust_primary_parameter(self, delta: int) -> bool:
        self.domination_threshold = max(1, self.domination_threshold + delta)
        return True


def default_rule_set() -> list[BaseCARule]:
    return [
        DiscretePropagationRule(activation_threshold=2),
        DiscretePropagationRule(activation_threshold=3, name="propagation_strict"),
        CyclicDominanceRule(domination_threshold=2),
    ]
