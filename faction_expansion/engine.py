"""Simulation engine for faction expansion with decay and competition."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from hexcell.core.coords import HexCoord
from hexcell.model.world import HexWorld

from .model import ExpansionConfig, FactionSpec


@dataclass(slots=True)
class FactionExpansionEngine:
    world: HexWorld
    factions: list[FactionSpec]
    config: ExpansionConfig = field(default_factory=ExpansionConfig)
    strengths: dict[HexCoord, dict[str, float]] = field(init=False)
    initial_strengths: dict[HexCoord, dict[str, float]] = field(init=False)
    step_index: int = field(default=0, init=False)
    faction_map: dict[str, FactionSpec] = field(init=False)

    def __post_init__(self) -> None:
        self.config.validate()
        self.faction_map = {faction.id: faction for faction in self.factions}
        self.strengths = self._empty_strengths()
        self.initial_strengths = self._empty_strengths()
        self.reset_to_sources(update_initial=True)

    def _empty_strengths(self) -> dict[HexCoord, dict[str, float]]:
        return {
            coord: {faction.id: 0.0 for faction in self.factions}
            for coord in self.world.all_coords()
        }

    def reset_to_sources(self, update_initial: bool = True) -> None:
        self.strengths = self._empty_strengths()
        for faction in self.factions:
            if self.world.has_cell(faction.source_coord):
                self.strengths[faction.source_coord][faction.id] = faction.source_power
        if update_initial:
            self.initial_strengths = {
                coord: dict(values) for coord, values in self.strengths.items()
            }
        self.step_index = 0

    def reset(self) -> None:
        self.strengths = {
            coord: dict(values) for coord, values in self.initial_strengths.items()
        }
        self.step_index = 0

    def step(self) -> dict[HexCoord, dict[str, float]]:
        next_strengths = self._empty_strengths()
        for coord in self.world.all_coords():
            raw_values: dict[str, float] = {}
            neighbors = self.world.neighbors(coord)
            for faction in self.factions:
                current = self.strengths[coord][faction.id]
                neighbor_mean = 0.0
                if neighbors:
                    neighbor_mean = (
                        sum(self.strengths[item][faction.id] for item in neighbors) / len(neighbors)
                    )
                raw_value = (
                    self.config.retain_rate * current
                    + self.config.spread_rate * neighbor_mean
                )
                if coord == faction.source_coord:
                    raw_value += faction.source_power
                raw_values[faction.id] = raw_value

            for faction in self.factions:
                rival_max = max(
                    raw_values[other.id] for other in self.factions if other.id != faction.id
                )
                value = max(
                    0.0,
                    raw_values[faction.id] - self.config.competition_rate * rival_max,
                )
                if value < self.config.min_strength:
                    value = 0.0
                next_strengths[coord][faction.id] = min(value, self.config.max_strength)

        self.strengths = next_strengths
        self.step_index += 1
        return {
            coord: dict(values) for coord, values in self.strengths.items()
        }

    def sorted_strengths(self, coord: HexCoord) -> list[tuple[str, float]]:
        self._require_cell(coord)
        values = self.strengths[coord]
        return sorted(values.items(), key=lambda item: item[1], reverse=True)

    def owner(self, coord: HexCoord) -> str | None:
        strengths = self.sorted_strengths(coord)
        top_id, top_value = strengths[0]
        if top_value < self.config.claim_threshold:
            return None
        return top_id

    def is_contested(self, coord: HexCoord) -> bool:
        strengths = self.sorted_strengths(coord)
        top_value = strengths[0][1]
        second_value = strengths[1][1] if len(strengths) > 1 else 0.0
        if top_value < self.config.min_strength or second_value < self.config.min_strength:
            return False
        return second_value / top_value >= self.config.contested_ratio

    def owner_counts(self) -> dict[str, int]:
        counts = {faction.id: 0 for faction in self.factions}
        counts["neutral"] = 0
        for coord in self.world.all_coords():
            owner = self.owner(coord)
            if owner is None:
                counts["neutral"] += 1
            else:
                counts[owner] += 1
        return counts

    def cell_info(self, coord: HexCoord) -> dict[str, Any]:
        self._require_cell(coord)
        owner_id = self.owner(coord)
        return {
            "coord": coord,
            "owner": owner_id,
            "owner_name": self.faction_map[owner_id].name if owner_id else None,
            "contested": self.is_contested(coord),
            "strengths": self.sorted_strengths(coord),
        }

    def faction_strength(self, coord: HexCoord, faction_id: str) -> float:
        self._require_cell(coord)
        if faction_id not in self.faction_map:
            raise ValueError(f"unknown faction: {faction_id}")
        return self.strengths[coord][faction_id]

    def _require_cell(self, coord: HexCoord) -> None:
        if not self.world.has_cell(coord):
            raise ValueError(f"cell {coord} does not exist")
