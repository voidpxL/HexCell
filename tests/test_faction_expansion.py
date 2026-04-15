"""Tests for the faction expansion demo engine."""

from __future__ import annotations

import unittest

from faction_expansion.engine import FactionExpansionEngine
from faction_expansion.model import ExpansionConfig, FactionSpec
from hexcell.model.world import HexWorld


class FactionExpansionEngineTests(unittest.TestCase):
    def build_engine(self) -> FactionExpansionEngine:
        world = HexWorld.from_hexagon(radius=3)
        factions = [
            FactionSpec(id="red", name="Red", color=(0.85, 0.25, 0.25), source_coord=(-2, 0)),
            FactionSpec(id="blue", name="Blue", color=(0.25, 0.35, 0.85), source_coord=(2, 0)),
        ]
        return FactionExpansionEngine(
            world=world,
            factions=factions,
            config=ExpansionConfig(
                retain_rate=0.78,
                spread_rate=0.36,
                competition_rate=0.62,
                min_strength=0.02,
                claim_threshold=0.08,
                contested_ratio=0.72,
                max_strength=8.0,
            ),
        )

    def test_sources_initialized(self) -> None:
        engine = self.build_engine()
        self.assertGreater(engine.faction_strength((-2, 0), "red"), 0.0)
        self.assertGreater(engine.faction_strength((2, 0), "blue"), 0.0)

    def test_expansion_reaches_neighbor(self) -> None:
        engine = self.build_engine()
        engine.step()
        self.assertGreater(engine.faction_strength((-1, 0), "red"), 0.0)
        self.assertGreater(engine.faction_strength((1, 0), "blue"), 0.0)

    def test_front_becomes_contested(self) -> None:
        engine = self.build_engine()
        for _ in range(8):
            engine.step()
        self.assertTrue(engine.is_contested((0, 0)))

    def test_reset_restores_initial_sources(self) -> None:
        engine = self.build_engine()
        engine.step()
        engine.reset()
        self.assertEqual(engine.step_index, 0)
        self.assertGreater(engine.faction_strength((-2, 0), "red"), 0.0)
        self.assertEqual(engine.faction_strength((0, 0), "red"), 0.0)


if __name__ == "__main__":
    unittest.main()
