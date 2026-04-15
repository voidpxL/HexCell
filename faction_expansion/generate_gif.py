"""Generate a GIF preview for the faction expansion demo."""

from __future__ import annotations

from pathlib import Path
import sys

import matplotlib
from PIL import Image

matplotlib.use("Agg")

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

import matplotlib.pyplot as plt

from faction_expansion.demo import build_demo_engine
from faction_expansion.viewer import FactionExpansionViewer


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


def generate_faction_expansion_gif(output_path: Path) -> None:
    engine = build_demo_engine(radius=8)
    viewer = FactionExpansionViewer(engine=engine, hex_size=0.95, interval_ms=280)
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
        add_frame(350)

    viewer.select_coord((1, -1))
    add_frame(600)

    for _ in range(5):
        viewer.step()
        add_frame(320)

    viewer.select_coord((0, 0))
    add_frame(700)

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

    viewer.close()
    plt.close(fig)


def main() -> None:
    output = ROOT / "docs" / "assets" / "faction_expansion.gif"
    generate_faction_expansion_gif(output)
    print(f"Generated {output}")


if __name__ == "__main__":
    main()
