"""Object model stored inside the hex world."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from hexcell.core.coords import HexCoord


@dataclass(slots=True)
class HexObject:
    """Lightweight simulation object placed on the map."""

    id: str
    type: str
    layer: str
    position: HexCoord | None = None
    attrs: dict[str, Any] = field(default_factory=dict)
    state: dict[str, Any] = field(default_factory=dict)
