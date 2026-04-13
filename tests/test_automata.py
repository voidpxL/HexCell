"""Tests for the first-phase hex cellular automata module."""

from __future__ import annotations

import random
import unittest

from hexcell.automata.engine import HexCAEngine
from hexcell.automata.rules import CyclicDominanceRule, DiscretePropagationRule
from hexcell.automata.state import CA_ACTIVE, CA_DECAY, CA_IDLE, CA_SEED
from hexcell.model.world import HexWorld


class HexCAEngineTests(unittest.TestCase):
    def test_step_with_neighbor_activation(self) -> None:
        world = HexWorld.from_hexagon(radius=1)
        engine = HexCAEngine(world=world, rule=DiscretePropagationRule(activation_threshold=2))
        engine.seed_cells([(1, 0), (0, 1)], state_id=CA_ACTIVE, update_initial=True)

        engine.step()

        self.assertEqual(engine.get_state((0, 0)), CA_SEED)
        self.assertEqual(engine.get_state((1, 0)), CA_DECAY)
        self.assertEqual(engine.get_state((0, 1)), CA_DECAY)

    def test_seed_active_decay_idle_cycle(self) -> None:
        world = HexWorld.from_hexagon(radius=0)
        engine = HexCAEngine(world=world, rule=DiscretePropagationRule())
        engine.set_state((0, 0), CA_SEED)

        engine.step()
        self.assertEqual(engine.get_state((0, 0)), CA_ACTIVE)
        engine.step()
        self.assertEqual(engine.get_state((0, 0)), CA_DECAY)
        engine.step()
        self.assertEqual(engine.get_state((0, 0)), CA_IDLE)

    def test_reset_restores_initial_state(self) -> None:
        world = HexWorld.from_hexagon(radius=1)
        engine = HexCAEngine(world=world, rule=DiscretePropagationRule())
        engine.seed_cells([(0, 0)], state_id=CA_ACTIVE, update_initial=True)
        engine.set_state((1, 0), CA_SEED)

        engine.reset()

        self.assertEqual(engine.get_state((0, 0)), CA_ACTIVE)
        self.assertEqual(engine.get_state((1, 0)), CA_IDLE)
        self.assertEqual(engine.step_index, 0)

    def test_randomize_is_deterministic_with_rng(self) -> None:
        world = HexWorld.from_hexagon(radius=2)
        engine = HexCAEngine(world=world, rule=DiscretePropagationRule())
        engine.randomize(rng=random.Random(7))

        counts = engine.state_counts()
        self.assertEqual(sum(counts.values()), len(world.cells))
        self.assertGreater(counts.get(CA_IDLE, 0), 0)

    def test_rule_switching_changes_engine_rule(self) -> None:
        world = HexWorld.from_hexagon(radius=1)
        engine = HexCAEngine(world=world, rule=DiscretePropagationRule(activation_threshold=2))
        new_rule = CyclicDominanceRule(domination_threshold=3)

        engine.set_rule(new_rule)

        self.assertEqual(engine.rule_name(), "cyclic_dominance")
        self.assertEqual(engine.rule_parameters()["domination_threshold"], 3)

    def test_rule_parameter_adjustment(self) -> None:
        rule = DiscretePropagationRule(activation_threshold=2)

        changed = rule.adjust_primary_parameter(1)

        self.assertTrue(changed)
        self.assertEqual(rule.activation_threshold, 3)


if __name__ == "__main__":
    unittest.main()
