"""Smoke tests for the faction expansion viewer."""

from __future__ import annotations

import unittest

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from faction_expansion.demo import build_demo_engine
from faction_expansion.viewer import FactionExpansionViewer


class FactionExpansionViewerTests(unittest.TestCase):
    def test_draw_select_and_step(self) -> None:
        engine = build_demo_engine(radius=4)
        viewer = FactionExpansionViewer(engine=engine, hex_size=10.0)
        fig, _ = viewer.draw()

        viewer.select_coord((0, 0))
        self.assertEqual(viewer.selected_coord, (0, 0))
        self.assertIn("Selected: (0, 0)", viewer.ax.get_title())

        before = engine.step_index
        viewer.step()
        self.assertEqual(engine.step_index, before + 1)
        self.assertIn("owner counts:", viewer.info_text_artist.get_text())

        viewer.close()
        plt.close(fig)


if __name__ == "__main__":
    unittest.main()
