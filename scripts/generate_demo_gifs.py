"""Generate demo GIFs for the README."""

from __future__ import annotations

from pathlib import Path
import sys

import matplotlib
from PIL import Image

matplotlib.use("Agg")

import matplotlib.pyplot as plt


ROOT = Path(__file__).resolve().parents[1]
ASSET_DIR = ROOT / "docs" / "assets"
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from hexcell.app.demo import build_demo_world
from hexcell.automata.demo import build_ca_demo_engine
from hexcell.automata.viewer import HexCAViewer
from hexcell.render.mpl_renderer import MatplotlibHexRenderer


def _capture_figure(fig) -> Image.Image:
    fig.canvas.draw()
    width, height = fig.canvas.get_width_height()
    return Image.frombuffer(
        "RGBA",
        (width, height),
        fig.canvas.buffer_rgba(),
        "raw",
        "RGBA",
        0,
        1,
    ).convert("P", palette=Image.ADAPTIVE)


def _save_gif(frames: list[Image.Image], durations: list[int], output_path: Path) -> None:
    output_path.parent.mkdir(parents=True, exist_ok=True)
    frames[0].save(
        output_path,
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=False,
        disposal=2,
    )


def generate_hex_explorer_gif(output_path: Path) -> None:
    world = build_demo_world(radius=3)
    renderer = MatplotlibHexRenderer(
        world=world,
        hex_size=0.9,
        show_coords=True,
        show_objects=True,
    )
    fig, _ = renderer.draw()

    frames: list[Image.Image] = []
    durations: list[int] = []

    def add_frame(duration: int) -> None:
        frames.append(_capture_figure(fig))
        durations.append(duration)

    add_frame(700)
    renderer.select_coord((0, 0))
    add_frame(700)
    renderer.set_anchor_coord((2, -1))
    add_frame(700)
    renderer.toggle_overlay("neighbors")
    add_frame(700)
    renderer.toggle_overlay("line")
    add_frame(700)
    renderer.toggle_overlay("range")
    add_frame(700)
    renderer.set_overlay_radius(3)
    add_frame(900)

    _save_gif(frames, durations, output_path)
    plt.close(fig)


def generate_ca_viewer_gif(output_path: Path) -> None:
    engine, rules = build_ca_demo_engine(radius=4)
    viewer = HexCAViewer(
        engine=engine,
        hex_size=0.9,
        show_coords=False,
        interval_ms=300,
        available_rules=rules,
    )
    fig, _ = viewer.draw()
    viewer.select_coord((0, 0))

    frames: list[Image.Image] = []
    durations: list[int] = []

    def add_frame(duration: int) -> None:
        frames.append(_capture_figure(fig))
        durations.append(duration)

    add_frame(700)
    for _ in range(3):
        viewer.step()
        add_frame(400)

    viewer.cycle_rule()
    add_frame(700)
    viewer.adjust_rule_parameter(1)
    add_frame(700)
    viewer.randomize()
    add_frame(700)
    for _ in range(3):
        viewer.step()
        add_frame(400)

    _save_gif(frames, durations, output_path)
    viewer.close()
    plt.close(fig)


def main() -> None:
    generate_hex_explorer_gif(ASSET_DIR / "hex_explorer.gif")
    generate_ca_viewer_gif(ASSET_DIR / "ca_viewer.gif")
    print(f"Generated GIFs in {ASSET_DIR}")


if __name__ == "__main__":
    main()
