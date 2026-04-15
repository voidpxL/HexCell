"""Simulation engine for faction expansion with persistent frontier conflict."""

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
    control_owner: dict[HexCoord, str | None] = field(init=False)
    initial_control_owner: dict[HexCoord, str | None] = field(init=False)
    control_points: dict[HexCoord, float] = field(init=False)
    initial_control_points: dict[HexCoord, float] = field(init=False)
    step_index: int = field(default=0, init=False)
    faction_map: dict[str, FactionSpec] = field(init=False)

    def __post_init__(self) -> None:
        self.config.validate()
        self.faction_map = {faction.id: faction for faction in self.factions}
        self.strengths = self._empty_strengths()
        self.initial_strengths = self._empty_strengths()
        self.control_owner = {coord: None for coord in self.world.all_coords()}
        self.initial_control_owner = dict(self.control_owner)
        self.control_points = {coord: 0.0 for coord in self.world.all_coords()}
        self.initial_control_points = dict(self.control_points)
        self.reset_to_sources(update_initial=True)

    def _empty_strengths(self) -> dict[HexCoord, dict[str, float]]:
        return {
            coord: {faction.id: 0.0 for faction in self.factions}
            for coord in self.world.all_coords()
        }

    def reset_to_sources(self, update_initial: bool = True) -> None:
        self.strengths = self._empty_strengths()
        self.control_owner = {coord: None for coord in self.world.all_coords()}
        self.control_points = {coord: 0.0 for coord in self.world.all_coords()}
        for faction in self.factions:
            if self.world.has_cell(faction.source_coord):
                self.strengths[faction.source_coord][faction.id] = faction.source_power
                self.control_owner[faction.source_coord] = faction.id
                self.control_points[faction.source_coord] = self.config.control_initial

        if update_initial:
            self.initial_strengths = {
                coord: dict(values) for coord, values in self.strengths.items()
            }
            self.initial_control_owner = dict(self.control_owner)
            self.initial_control_points = dict(self.control_points)
        self.step_index = 0

    def reset(self) -> None:
        self.strengths = {
            coord: dict(values) for coord, values in self.initial_strengths.items()
        }
        self.control_owner = dict(self.initial_control_owner)
        self.control_points = dict(self.initial_control_points)
        self.step_index = 0

    def step(self) -> dict[HexCoord, dict[str, float]]:
        next_strengths = self._compute_next_strengths()
        next_control_owner: dict[HexCoord, str | None] = {}
        next_control_points: dict[HexCoord, float] = {}

        for coord in self.world.all_coords():
            owner, points = self._next_control_state(coord, next_strengths[coord])
            next_control_owner[coord] = owner
            next_control_points[coord] = points

        self.strengths = next_strengths
        self.control_owner = next_control_owner
        self.control_points = next_control_points
        self.step_index += 1
        return {coord: dict(values) for coord, values in self.strengths.items()}

    def _compute_next_strengths(self) -> dict[HexCoord, dict[str, float]]:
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
                raw_values[faction.id] = min(raw_value, self.config.max_strength)

            total_raw = sum(raw_values.values())
            for faction in self.factions:
                rival_pressure = max(0.0, total_raw - raw_values[faction.id])
                value = raw_values[faction.id] / (1.0 + self.config.competition_rate * rival_pressure)
                if value < self.config.min_strength:
                    value = 0.0
                next_strengths[coord][faction.id] = min(value, self.config.max_strength)
        return next_strengths

    def _next_control_state(
        self,
        coord: HexCoord,
        next_values: dict[str, float],
    ) -> tuple[str | None, float]:
        owner = self.control_owner[coord]
        control = self.control_points[coord]
        ranked = self._sorted_values(next_values)
        top_id, top_value = ranked[0]
        second_id, second_value = ranked[1]
        contested = self._is_contested_from_values(next_values)

        if owner is None:
            if top_value < self.config.control_capture_threshold:
                return None, 0.0
            if contested:
                return None, 0.0
            return top_id, self.config.control_initial

        owner_value = next_values[owner]
        challenger_id, challenger_value = (
            (top_id, top_value) if top_id != owner else (second_id, second_value)
        )

        if contested:
            new_control = control - self.config.control_contested_decay * max(
                challenger_value,
                self.config.min_strength,
            )
        elif challenger_id is not None and challenger_value > owner_value + self.config.takeover_margin:
            delta = challenger_value - owner_value
            new_control = control - self.config.control_attack_decay * delta
        else:
            new_control = control + self.config.control_recovery_rate * owner_value

        new_control = max(0.0, min(self.config.control_max, new_control))
        if new_control > 0:
            return owner, new_control

        if top_value < self.config.control_capture_threshold:
            return None, 0.0
        if contested:
            return None, 0.0
        return top_id, self.config.control_initial

    def sorted_strengths(self, coord: HexCoord) -> list[tuple[str, float]]:
        self._require_cell(coord)
        return self._sorted_values(self.strengths[coord])

    def owner(self, coord: HexCoord) -> str | None:
        self._require_cell(coord)
        return self.control_owner[coord]

    def influence_leader(self, coord: HexCoord) -> str | None:
        strengths = self.sorted_strengths(coord)
        top_id, top_value = strengths[0]
        if top_value < self.config.claim_threshold:
            return None
        return top_id

    def control_strength(self, coord: HexCoord) -> float:
        self._require_cell(coord)
        return self.control_points[coord]

    def is_contested(self, coord: HexCoord) -> bool:
        self._require_cell(coord)
        return self._is_contested_from_values(self.strengths[coord])

    def owner_counts(self) -> dict[str, int]:
        counts = {faction.id: 0 for faction in self.factions}
        counts["neutral"] = 0
        for coord in self.world.all_coords():
            owner = self.control_owner[coord]
            if owner is None:
                counts["neutral"] += 1
            else:
                counts[owner] += 1
        return counts

    def cell_info(self, coord: HexCoord) -> dict[str, Any]:
        self._require_cell(coord)
        owner_id = self.control_owner[coord]
        leader_id = self.influence_leader(coord)
        return {
            "coord": coord,
            "owner": owner_id,
            "owner_name": self.faction_map[owner_id].name if owner_id else None,
            "leader": leader_id,
            "leader_name": self.faction_map[leader_id].name if leader_id else None,
            "control_points": self.control_points[coord],
            "contested": self.is_contested(coord),
            "strengths": self.sorted_strengths(coord),
        }

    def faction_strength(self, coord: HexCoord, faction_id: str) -> float:
        self._require_cell(coord)
        if faction_id not in self.faction_map:
            raise ValueError(f"unknown faction: {faction_id}")
        return self.strengths[coord][faction_id]

    def _is_contested_from_values(self, values: dict[str, float]) -> bool:
        ranked = self._sorted_values(values)
        top_value = ranked[0][1]
        second_value = ranked[1][1] if len(ranked) > 1 else 0.0
        if top_value < self.config.claim_threshold or second_value < self.config.claim_threshold:
            return False
        return second_value / top_value >= self.config.contested_ratio

    @staticmethod
    def _sorted_values(values: dict[str, float]) -> list[tuple[str, float]]:
        return sorted(values.items(), key=lambda item: item[1], reverse=True)

    def _require_cell(self, coord: HexCoord) -> None:
        if not self.world.has_cell(coord):
            raise ValueError(f"cell {coord} does not exist")
