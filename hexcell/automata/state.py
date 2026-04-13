"""State definitions for the first discrete hex cellular automaton."""

from __future__ import annotations

from collections.abc import Iterable

from hexcell.core.coords import HexCoord
from hexcell.model.world import HexWorld

CA_IDLE = 0
CA_SEED = 1
CA_ACTIVE = 2
CA_DECAY = 3

STATE_NAMES: dict[int, str] = {
    CA_IDLE: "idle",
    CA_SEED: "seed",
    CA_ACTIVE: "active",
    CA_DECAY: "decay",
}

STATE_COLORS: dict[int, str] = {
    CA_IDLE: "#f3f4f6",
    CA_SEED: "#f4d35e",
    CA_ACTIVE: "#ee6c4d",
    CA_DECAY: "#7b8fa1",
}

EDITABLE_STATES: tuple[int, ...] = (
    CA_IDLE,
    CA_SEED,
    CA_ACTIVE,
    CA_DECAY,
)


def empty_state_map(world: HexWorld, default_state: int = CA_IDLE) -> dict[HexCoord, int]:
    return {coord: default_state for coord in world.all_coords()}


def sparse_seed_state_map(
    world: HexWorld,
    seeds: Iterable[HexCoord],
    seed_state: int = CA_ACTIVE,
    default_state: int = CA_IDLE,
) -> dict[HexCoord, int]:
    states = empty_state_map(world, default_state=default_state)
    for coord in seeds:
        if world.has_cell(coord):
            states[coord] = seed_state
    return states
