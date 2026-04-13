"""Topology container for a finite hex grid."""

from __future__ import annotations

from dataclasses import dataclass

from .coords import (
    HEX_DIRECTIONS,
    HexCoord,
    add_hex,
    hex_distance,
    hex_linedraw,
    hex_ring,
    hex_spiral,
)


@dataclass(frozen=True)
class HexGrid:
    """Finite topology for a set of valid axial coordinates."""

    coords: frozenset[HexCoord]

    @classmethod
    def from_hexagon(cls, radius: int) -> "HexGrid":
        if radius < 0:
            raise ValueError("radius must be non-negative")

        coords: set[HexCoord] = set()
        for q in range(-radius, radius + 1):
            r1 = max(-radius, -q - radius)
            r2 = min(radius, -q + radius)
            for r in range(r1, r2 + 1):
                coords.add((q, r))
        return cls(coords=frozenset(coords))

    def has(self, coord: HexCoord) -> bool:
        return coord in self.coords

    def all_coords(self) -> list[HexCoord]:
        return sorted(self.coords, key=lambda item: (item[1], item[0]))

    def neighbors(self, coord: HexCoord) -> list[HexCoord]:
        if coord not in self.coords:
            return []
        results: list[HexCoord] = []
        for delta in HEX_DIRECTIONS:
            candidate = add_hex(coord, delta)
            if candidate in self.coords:
                results.append(candidate)
        return results

    def distance(self, a: HexCoord, b: HexCoord) -> int:
        if a not in self.coords or b not in self.coords:
            raise ValueError("both coordinates must exist in the grid")
        return hex_distance(a, b)

    def line(self, a: HexCoord, b: HexCoord) -> list[HexCoord]:
        if a not in self.coords or b not in self.coords:
            raise ValueError("both coordinates must exist in the grid")
        return [coord for coord in hex_linedraw(a, b) if coord in self.coords]

    def ring(self, center: HexCoord, radius: int) -> list[HexCoord]:
        if center not in self.coords:
            raise ValueError("center must exist in the grid")
        return [coord for coord in hex_ring(center, radius) if coord in self.coords]

    def spiral(self, center: HexCoord, radius: int) -> list[HexCoord]:
        if center not in self.coords:
            raise ValueError("center must exist in the grid")
        return [coord for coord in hex_spiral(center, radius) if coord in self.coords]
