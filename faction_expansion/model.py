"""State models for the faction expansion demo."""

from __future__ import annotations

from dataclasses import dataclass

from hexcell.core.coords import HexCoord

ColorRGB = tuple[float, float, float]


@dataclass(frozen=True, slots=True)
class FactionSpec:
    id: str
    name: str
    color: ColorRGB
    source_coord: HexCoord
    source_power: float = 1.6


@dataclass(slots=True)
class ExpansionConfig:
    retain_rate: float = 0.78
    spread_rate: float = 0.36
    competition_rate: float = 0.62
    min_strength: float = 0.02
    claim_threshold: float = 0.08
    contested_ratio: float = 0.72
    max_strength: float = 8.0

    def validate(self) -> None:
        if self.retain_rate < 0:
            raise ValueError("retain_rate must be non-negative")
        if self.spread_rate < 0:
            raise ValueError("spread_rate must be non-negative")
        if self.competition_rate < 0:
            raise ValueError("competition_rate must be non-negative")
        if self.min_strength < 0:
            raise ValueError("min_strength must be non-negative")
        if self.claim_threshold < 0:
            raise ValueError("claim_threshold must be non-negative")
        if self.contested_ratio < 0:
            raise ValueError("contested_ratio must be non-negative")
        if self.max_strength <= 0:
            raise ValueError("max_strength must be positive")
