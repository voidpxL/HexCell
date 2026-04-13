"""Renderer smoke tests using a non-interactive backend."""

from __future__ import annotations

import unittest

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt

from hexcell.app.demo import build_demo_world
from hexcell.render.mpl_renderer import MatplotlibHexRenderer


class RendererTests(unittest.TestCase):
    def test_draw_and_select(self) -> None:
        world = build_demo_world(radius=1)
        renderer = MatplotlibHexRenderer(world=world, hex_size=10.0)
        fig, _ = renderer.draw()

        self.assertEqual(len(renderer.cell_patches), 7)

        renderer.select_coord((0, 0))
        self.assertEqual(renderer.selected_coord, (0, 0))
        self.assertIn("(0, 0)", renderer.ax.get_title())
        self.assertIn("selected: (0, 0)", renderer.info_text_artist.get_text())

        renderer.set_anchor_coord((1, 0))
        renderer.toggle_overlay("line")
        self.assertTrue(renderer.overlay_modes["line"])
        self.assertGreater(len(renderer.overlay_artists), 0)

        plt.close(fig)


if __name__ == "__main__":
    unittest.main()
