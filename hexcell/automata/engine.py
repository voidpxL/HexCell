"""Execution engine for hex cellular automata."""

from __future__ import annotations

import random
from collections import Counter
from dataclasses import dataclass, field

from hexcell.core.coords import HexCoord
from hexcell.model.world import HexWorld

from .rules import BaseCARule, RuleContext
from .state import CA_ACTIVE, CA_IDLE, EDITABLE_STATES, empty_state_map


@dataclass(slots=True)
class HexCAEngine:
    """Owns CA state independently from the map world and updates it step by step."""

    world: HexWorld
    rule: BaseCARule
    current_states: dict[HexCoord, int] = field(init=False)
    initial_states: dict[HexCoord, int] = field(init=False)
    step_index: int = field(default=0, init=False)

    def __post_init__(self) -> None:
        self.current_states = empty_state_map(self.world)
        self.initial_states = dict(self.current_states)

    def initialize(self, state_map: dict[HexCoord, int]) -> None:
        self.current_states = empty_state_map(self.world)
        for coord, state_id in state_map.items():
            if self.world.has_cell(coord):
                self.current_states[coord] = state_id
        self.initial_states = dict(self.current_states)
        self.step_index = 0

    def reset(self) -> None:
        self.current_states = dict(self.initial_states)
        self.step_index = 0

    def clear(self, state_id: int = CA_IDLE) -> None:
        self.current_states = empty_state_map(self.world, default_state=state_id)
        self.initial_states = dict(self.current_states)
        self.step_index = 0

    def get_state(self, coord: HexCoord) -> int:
        if not self.world.has_cell(coord):
            raise ValueError(f"cell {coord} does not exist")
        return self.current_states[coord]

    def set_state(self, coord: HexCoord, state_id: int, update_initial: bool = False) -> None:
        if state_id not in EDITABLE_STATES:
            raise ValueError(f"unsupported CA state: {state_id}")
        if not self.world.has_cell(coord):
            raise ValueError(f"cell {coord} does not exist")
        self.current_states[coord] = state_id
        if update_initial:
            self.initial_states[coord] = state_id

    def step(self) -> dict[HexCoord, int]:
        next_states: dict[HexCoord, int] = {}
        context = RuleContext(step_index=self.step_index)
        for coord in self.world.all_coords():
            current_state = self.current_states[coord]
            neighbor_states = [self.current_states[item] for item in self.world.neighbors(coord)]
            next_states[coord] = self.rule.next_state(coord, current_state, neighbor_states, context)
        self.current_states = next_states
        self.step_index += 1
        return dict(self.current_states)

    def set_rule(self, rule: BaseCARule) -> None:
        self.rule = rule

    def rule_name(self) -> str:
        return getattr(self.rule, "name", self.rule.__class__.__name__)

    def rule_description(self) -> str:
        return self.rule.describe()

    def rule_parameters(self) -> dict[str, int | float | str | bool]:
        return self.rule.parameter_items()

    def state_counts(self) -> dict[int, int]:
        counts = Counter(self.current_states.values())
        return dict(sorted(counts.items()))

    def randomize(
        self,
        active_probability: float = 0.12,
        seed_probability: float = 0.05,
        decay_probability: float = 0.03,
        rng: random.Random | None = None,
        update_initial: bool = True,
    ) -> None:
        if active_probability < 0 or seed_probability < 0 or decay_probability < 0:
            raise ValueError("probabilities must be non-negative")
        total = active_probability + seed_probability + decay_probability
        if total > 1.0:
            raise ValueError("sum of non-idle probabilities must not exceed 1")

        generator = rng or random.Random()
        states = empty_state_map(self.world)
        for coord in self.world.all_coords():
            value = generator.random()
            if value < active_probability:
                states[coord] = CA_ACTIVE
            elif value < active_probability + seed_probability:
                states[coord] = 1
            elif value < active_probability + seed_probability + decay_probability:
                states[coord] = 3
            else:
                states[coord] = CA_IDLE

        self.current_states = states
        if update_initial:
            self.initial_states = dict(states)
        self.step_index = 0

    def seed_cells(
        self,
        coords: list[HexCoord],
        state_id: int = CA_ACTIVE,
        update_initial: bool = True,
    ) -> None:
        for coord in coords:
            if self.world.has_cell(coord):
                self.current_states[coord] = state_id
                if update_initial:
                    self.initial_states[coord] = state_id
