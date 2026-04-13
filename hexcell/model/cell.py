"""Cell state container for a hex world."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from hexcell.core.coords import HexCoord


@dataclass(slots=True)
class HexCell:
    """A single hex cell with static attrs, dynamic state, and layered objects."""

    coord: HexCoord
    attrs: dict[str, Any] = field(default_factory=dict)
    state: dict[str, Any] = field(default_factory=dict)
    layers: dict[str, set[str]] = field(default_factory=dict)

    def add_object(self, layer: str, object_id: str) -> None:
        self.layers.setdefault(layer, set()).add(object_id)

    def remove_object(self, layer: str, object_id: str) -> None:
        layer_items = self.layers.get(layer)
        if layer_items is None:
            return

        layer_items.discard(object_id)
        if not layer_items:
            self.layers.pop(layer, None)

    def object_ids(self, layer: str | None = None) -> list[str]:
        if layer is not None:
            return sorted(self.layers.get(layer, set()))

        results: list[str] = []
        for layer_name in sorted(self.layers):
            results.extend(sorted(self.layers[layer_name]))
        return results
