"""Smoke tests for the first-stage hex world."""

from __future__ import annotations

import unittest

from hexcell.core.coords import axial_to_pixel, hex_distance, hex_range, hex_round, pixel_to_axial
from hexcell.core.grid import HexGrid
from hexcell.model.obj import HexObject
from hexcell.model.world import HexWorld


class HexGeometryTests(unittest.TestCase):
    def test_hex_distance(self) -> None:
        self.assertEqual(hex_distance((0, 0), (1, -1)), 1)
        self.assertEqual(hex_distance((0, 0), (2, -1)), 2)

    def test_hex_range_count(self) -> None:
        self.assertEqual(len(hex_range((0, 0), 2)), 19)

    def test_pixel_round_trip_on_center(self) -> None:
        coord = (2, -1)
        center = axial_to_pixel(coord, size=10.0)
        fractional = pixel_to_axial(center[0], center[1], size=10.0)
        self.assertEqual(hex_round(fractional), coord)


class HexWorldTests(unittest.TestCase):
    def test_hexagon_grid_cell_count(self) -> None:
        grid = HexGrid.from_hexagon(radius=2)
        self.assertEqual(len(grid.coords), 19)

    def test_neighbors_of_center(self) -> None:
        world = HexWorld.from_hexagon(radius=2)
        self.assertEqual(len(world.neighbors((0, 0))), 6)

    def test_object_add_and_move(self) -> None:
        world = HexWorld.from_hexagon(radius=1)
        obj = HexObject(id="uav_001", type="uav", layer="unit")
        world.add_object(obj, (0, 0))
        world.move_object("uav_001", (1, 0))

        self.assertEqual(world.objects["uav_001"].position, (1, 0))
        self.assertEqual(world.get_cell((0, 0)).layers, {})
        self.assertEqual(world.get_cell((1, 0)).object_ids(layer="unit"), ["uav_001"])


if __name__ == "__main__":
    unittest.main()
