"""Smoke tests for the CA viewer using a non-interactive backend."""

from __future__ import annotations

import unittest

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from hexcell.automata.demo import build_ca_demo_engine
from hexcell.automata.state import CA_ACTIVE
from hexcell.automata.viewer import HexCAViewer


class HexCAViewerTests(unittest.TestCase):
    def test_draw_select_and_step(self) -> None:
        engine, rules = build_ca_demo_engine(radius=2)
        viewer = HexCAViewer(engine=engine, hex_size=10.0, available_rules=rules)
        fig, _ = viewer.draw()

        viewer.select_coord((0, 0))
        self.assertEqual(viewer.selected_coord, (0, 0))
        self.assertIn("Selected: (0, 0)", viewer.ax.get_title())

        viewer.set_selected_state(CA_ACTIVE)
        self.assertEqual(engine.get_state((0, 0)), CA_ACTIVE)

        before = engine.step_index
        viewer.step()
        self.assertEqual(engine.step_index, before + 1)
        self.assertIn("step:", viewer.info_text_artist.get_text())
        self.assertIn("rule:", viewer.info_text_artist.get_text())

        previous_name = engine.rule_name()
        viewer.cycle_rule()
        self.assertNotEqual(engine.rule_name(), previous_name)

        viewer.adjust_rule_parameter(1)
        self.assertTrue(engine.rule_parameters())

        viewer.close()
        plt.close(fig)


if __name__ == "__main__":
    unittest.main()
