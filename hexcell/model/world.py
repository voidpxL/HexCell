"""World state built on top of a hex grid topology."""

from __future__ import annotations

from typing import Any

from hexcell.core.coords import HexCoord
from hexcell.core.grid import HexGrid

from .cell import HexCell
from .obj import HexObject


class HexWorld:
    """Stateful world composed of cells and layered objects."""

    def __init__(self, grid: HexGrid):
        self.grid = grid
        self.cells: dict[HexCoord, HexCell] = {
            coord: HexCell(coord=coord) for coord in grid.all_coords()
        }
        self.objects: dict[str, HexObject] = {}

    @classmethod
    def from_hexagon(cls, radius: int) -> "HexWorld":
        return cls(HexGrid.from_hexagon(radius))

    def all_coords(self) -> list[HexCoord]:
        return self.grid.all_coords()

    def has_cell(self, coord: HexCoord) -> bool:
        return coord in self.cells

    def get_cell(self, coord: HexCoord) -> HexCell | None:
        return self.cells.get(coord)

    def neighbors(self, coord: HexCoord) -> list[HexCoord]:
        return self.grid.neighbors(coord)

    def line(self, start: HexCoord, end: HexCoord) -> list[HexCoord]:
        return self.grid.line(start, end)

    def ring(self, center: HexCoord, radius: int) -> list[HexCoord]:
        return self.grid.ring(center, radius)

    def spiral(self, center: HexCoord, radius: int) -> list[HexCoord]:
        return self.grid.spiral(center, radius)

    def add_object(self, obj: HexObject, coord: HexCoord) -> None:
        if obj.id in self.objects:
            raise ValueError(f"object {obj.id!r} already exists")
        if coord not in self.cells:
            raise ValueError(f"cell {coord} does not exist")

        obj.position = coord
        self.objects[obj.id] = obj
        self.cells[coord].add_object(obj.layer, obj.id)

    def remove_object(self, object_id: str) -> None:
        obj = self.objects.get(object_id)
        if obj is None:
            raise ValueError(f"object {object_id!r} not found")

        if obj.position is not None and obj.position in self.cells:
            self.cells[obj.position].remove_object(obj.layer, object_id)
        del self.objects[object_id]

    def move_object(self, object_id: str, coord: HexCoord) -> None:
        obj = self.objects.get(object_id)
        if obj is None:
            raise ValueError(f"object {object_id!r} not found")
        if coord not in self.cells:
            raise ValueError(f"cell {coord} does not exist")

        previous = obj.position
        if previous is not None:
            self.cells[previous].remove_object(obj.layer, object_id)

        self.cells[coord].add_object(obj.layer, object_id)
        obj.position = coord

    def objects_at(self, coord: HexCoord, layer: str | None = None) -> list[HexObject]:
        cell = self.cells.get(coord)
        if cell is None:
            raise ValueError(f"cell {coord} does not exist")

        return [self.objects[obj_id] for obj_id in cell.object_ids(layer=layer)]

    def layer_names(self) -> list[str]:
        return sorted({obj.layer for obj in self.objects.values()})

    def set_cell_attr(self, coord: HexCoord, key: str, value: Any) -> None:
        cell = self.cells.get(coord)
        if cell is None:
            raise ValueError(f"cell {coord} does not exist")
        cell.attrs[key] = value

    def set_cell_state(self, coord: HexCoord, key: str, value: Any) -> None:
        cell = self.cells.get(coord)
        if cell is None:
            raise ValueError(f"cell {coord} does not exist")
        cell.state[key] = value

    def cell_info(self, coord: HexCoord) -> dict[str, Any]:
        cell = self.cells.get(coord)
        if cell is None:
            raise ValueError(f"cell {coord} does not exist")

        return {
            "coord": cell.coord,
            "attrs": dict(cell.attrs),
            "state": dict(cell.state),
            "layers": {name: sorted(ids) for name, ids in sorted(cell.layers.items())},
        }
