"""Demo entry point for faction expansion with decay and competition."""

from __future__ import annotations

from pathlib import Path
import sys

if __package__ in {None, ""}:
    ROOT = Path(__file__).resolve().parents[1]
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))

from faction_expansion.engine import FactionExpansionEngine
from faction_expansion.model import ExpansionConfig, FactionSpec
from faction_expansion.viewer import FactionExpansionViewer
from hexcell.model.world import HexWorld


def build_demo_engine(radius: int = 8) -> FactionExpansionEngine:
    world = HexWorld.from_hexagon(radius=radius)
    factions = [
        FactionSpec(
            id="ember",
            name="Ember",
            color=(0.86, 0.29, 0.23),
            source_coord=(-radius + 2, 0),
            source_power=1.65,
        ),
        FactionSpec(
            id="tidal",
            name="Tidal",
            color=(0.21, 0.46, 0.88),
            source_coord=(radius - 2, 0),
            source_power=1.65,
        ),
        FactionSpec(
            id="verdant",
            name="Verdant",
            color=(0.20, 0.62, 0.34),
            source_coord=(0, -radius + 2),
            source_power=1.55,
        ),
    ]
    config = ExpansionConfig(
        retain_rate=0.78,
        spread_rate=0.36,
        competition_rate=0.62,
        min_strength=0.02,
        claim_threshold=0.08,
        contested_ratio=0.72,
        max_strength=8.0,
    )
    return FactionExpansionEngine(world=world, factions=factions, config=config)


def main() -> None:
    engine = build_demo_engine(radius=8)
    viewer = FactionExpansionViewer(engine=engine, hex_size=1.0, interval_ms=320)
    viewer.draw()
    viewer.select_coord((0, 0))
    viewer.show()


if __name__ == "__main__":
    main()
