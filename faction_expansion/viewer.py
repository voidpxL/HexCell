"""Matplotlib viewer for the faction expansion demo."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
import sys

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon

if __package__ in {None, ""}:
    ROOT = Path(__file__).resolve().parents[1]
    if str(ROOT) not in sys.path:
        sys.path.insert(0, str(ROOT))
    from faction_expansion.engine import FactionExpansionEngine
else:
    from .engine import FactionExpansionEngine

from hexcell.core.coords import HexCoord, hex_round, hex_to_pixel, make_layout, pixel_to_hex, polygon_corners


@dataclass(slots=True)
class ViewerStyle:
    neutral_color: tuple[float, float, float] = (0.93, 0.93, 0.95)
    contested_edge: tuple[float, float, float] = (0.08, 0.08, 0.08)
    selected_edge: tuple[float, float, float] = (0.05, 0.05, 0.05)
    source_edge: tuple[float, float, float] = (0.95, 0.95, 0.95)
    info_text_color: str = "#111827"


class FactionExpansionViewer:
    def __init__(
        self,
        engine: FactionExpansionEngine,
        hex_size: float = 1.0,
        origin: tuple[float, float] = (0.0, 0.0),
        show_coords: bool = False,
        interval_ms: int = 400,
        style: ViewerStyle | None = None,
    ) -> None:
        self.engine = engine
        self.world = engine.world
        self.layout = make_layout(size=hex_size, origin=origin, orientation="pointy")
        self.show_coords = show_coords
        self.interval_ms = interval_ms
        self.style = style or ViewerStyle()

        self.fig = None
        self.ax = None
        self.info_ax = None
        self.timer = None
        self.playing = False
        self.selected_coord: HexCoord | None = None
        self.cell_patches: dict[HexCoord, Polygon] = {}
        self.source_markers: list[Circle] = []
        self.info_text_artist = None

    def draw(self) -> tuple[plt.Figure, plt.Axes]:
        self.fig, (self.ax, self.info_ax) = plt.subplots(
            1,
            2,
            figsize=(12, 8),
            gridspec_kw={"width_ratios": [4.6, 1.8]},
        )
        self.ax.set_aspect("equal")
        self.ax.axis("off")
        self.info_ax.axis("off")
        self.cell_patches.clear()
        self.source_markers.clear()

        for coord in self.world.all_coords():
            patch = Polygon(
                polygon_corners(coord, self.layout),
                closed=True,
                facecolor=self._cell_color(coord),
                edgecolor=self._cell_edge_color(coord),
                linewidth=self._cell_linewidth(coord),
            )
            self.ax.add_patch(patch)
            self.cell_patches[coord] = patch

            if self.show_coords:
                center = hex_to_pixel(coord, self.layout)
                self.ax.text(center[0], center[1], f"{coord}", ha="center", va="center", fontsize=7)

        self._draw_sources()
        self._refresh_info_panel()
        self._refresh_status()
        self._autoscale()
        self.fig.canvas.mpl_connect("button_press_event", self._on_click)
        self.fig.canvas.mpl_connect("key_press_event", self._on_key_press)
        self.timer = self.fig.canvas.new_timer(interval=self.interval_ms)
        self.timer.add_callback(self._tick)
        return self.fig, self.ax

    def show(self) -> None:
        if self.fig is None:
            self.draw()
        plt.show()

    def close(self) -> None:
        if self.timer is not None:
            self.timer.stop()
            self.timer = None
        if self.fig is not None:
            plt.close(self.fig)

    def select_coord(self, coord: HexCoord | None) -> None:
        if coord is not None and not self.world.has_cell(coord):
            raise ValueError(f"cell {coord} does not exist")
        self.selected_coord = coord
        self._refresh_cells()
        self._refresh_info_panel()
        self._refresh_status()
        self._request_draw()

    def step(self) -> None:
        self.engine.step()
        self._refresh_cells()
        self._refresh_info_panel()
        self._refresh_status()
        self._request_draw()

    def reset(self) -> None:
        self.engine.reset()
        self._refresh_cells()
        self._refresh_info_panel()
        self._refresh_status()
        self._request_draw()

    def toggle_play(self) -> None:
        self.playing = not self.playing
        if self.timer is not None:
            if self.playing:
                self.timer.start()
            else:
                self.timer.stop()
        self._refresh_status()
        self._request_draw()

    def _draw_sources(self) -> None:
        for faction in self.engine.factions:
            center_x, center_y = hex_to_pixel(faction.source_coord, self.layout)
            marker = Circle(
                (center_x, center_y),
                radius=self.layout.size[0] * 0.18,
                facecolor=faction.color,
                edgecolor=self.style.source_edge,
                linewidth=1.4,
            )
            self.ax.add_patch(marker)
            self.source_markers.append(marker)

    def _refresh_cells(self) -> None:
        for coord, patch in self.cell_patches.items():
            patch.set_facecolor(self._cell_color(coord))
            patch.set_edgecolor(self._cell_edge_color(coord))
            patch.set_linewidth(self._cell_linewidth(coord))

    def _refresh_info_panel(self) -> None:
        self.info_ax.clear()
        self.info_ax.axis("off")
        counts = self.engine.owner_counts()
        lines = [
            "Faction Expansion",
            "",
            f"step: {self.engine.step_index}",
            f"playing: {self.playing}",
            "",
            "owner counts:",
        ]
        for faction in self.engine.factions:
            lines.append(f"  {faction.name}: {counts.get(faction.id, 0)}")
        lines.append(f"  neutral: {counts.get('neutral', 0)}")

        lines.extend(
            [
                "",
                "params:",
                f"  retain: {self.engine.config.retain_rate:.2f}",
                f"  spread: {self.engine.config.spread_rate:.2f}",
                f"  competition: {self.engine.config.competition_rate:.2f}",
                f"  capture_threshold: {self.engine.config.control_capture_threshold:.2f}",
                f"  control_init: {self.engine.config.control_initial:.2f}",
                f"  control_decay: {self.engine.config.control_contested_decay:.2f}",
                f"  contested_ratio: {self.engine.config.contested_ratio:.2f}",
                "",
                "selected:",
            ]
        )
        if self.selected_coord is None:
            lines.append("  none")
        else:
            info = self.engine.cell_info(self.selected_coord)
            lines.append(f"  coord: {info['coord']}")
            lines.append(f"  owner: {info['owner_name'] or 'neutral'}")
            lines.append(f"  leader: {info['leader_name'] or 'none'}")
            lines.append(f"  control: {info['control_points']:.3f}")
            lines.append(f"  contested: {info['contested']}")
            lines.append("  strengths:")
            for faction_id, value in info["strengths"]:
                faction = self.engine.faction_map[faction_id]
                lines.append(f"    {faction.name}: {value:.3f}")

        lines.extend(
            [
                "",
                "controls:",
                "  left click: select",
                "  space: step",
                "  p: play/pause",
                "  r: reset",
            ]
        )

        self.info_text_artist = self.info_ax.text(
            0.02,
            0.98,
            "\n".join(lines),
            va="top",
            ha="left",
            fontsize=9,
            color=self.style.info_text_color,
            family="monospace",
        )

    def _refresh_status(self) -> None:
        selected_text = "None" if self.selected_coord is None else str(self.selected_coord)
        title = (
            f"Faction Expansion | Step: {self.engine.step_index} | "
            f"Selected: {selected_text} | Playing: {self.playing}"
        )
        self.ax.set_title(title)
        manager = getattr(self.fig.canvas, "manager", None)
        if manager is not None and hasattr(manager, "set_window_title"):
            manager.set_window_title(title)

    def _request_draw(self) -> None:
        if self.fig is not None:
            self.fig.canvas.draw_idle()

    def _on_click(self, event) -> None:
        if self.ax is None or event.inaxes != self.ax:
            return
        if event.xdata is None or event.ydata is None:
            return
        coord = hex_round(pixel_to_hex((event.xdata, event.ydata), self.layout))
        if self.world.has_cell(coord):
            print(f"Selected cell: {coord} -> {self.engine.cell_info(coord)}")
            self.select_coord(coord)

    def _on_key_press(self, event) -> None:
        if event.key == " ":
            self.step()
        elif event.key == "p":
            self.toggle_play()
        elif event.key == "r":
            self.reset()
        elif event.key == "escape":
            self.playing = False
            if self.timer is not None:
                self.timer.stop()
            self._refresh_status()
            self._request_draw()

    def _tick(self) -> None:
        if self.playing:
            self.step()

    def _autoscale(self) -> None:
        centers = [hex_to_pixel(coord, self.layout) for coord in self.world.all_coords()]
        xs = [point[0] for point in centers]
        ys = [point[1] for point in centers]
        margin = self.layout.size[0] * 2.0
        self.ax.set_xlim(min(xs) - margin, max(xs) + margin)
        self.ax.set_ylim(min(ys) - margin, max(ys) + margin)

    def _cell_color(self, coord: HexCoord) -> tuple[float, float, float]:
        strengths = self.engine.sorted_strengths(coord)
        top_id, top_value = strengths[0]
        second_id, second_value = strengths[1]
        total = sum(value for _, value in strengths)
        if total <= self.engine.config.min_strength:
            return self.style.neutral_color

        if self.engine.is_contested(coord) and second_value > 0:
            top_color = self.engine.faction_map[top_id].color
            second_color = self.engine.faction_map[second_id].color
            weight = top_value / (top_value + second_value)
            base = self._mix_colors(top_color, second_color, weight)
        elif self.engine.owner(coord) is not None:
            base = self.engine.faction_map[self.engine.owner(coord)].color
        elif self.engine.influence_leader(coord) is not None:
            base = self.engine.faction_map[top_id].color
        else:
            base = self.style.neutral_color

        owner = self.engine.owner(coord)
        if owner is not None:
            intensity = min(1.0, self.engine.control_strength(coord) / self.engine.config.control_max)
            return self._mix_colors(self.style.neutral_color, base, 0.35 + 0.65 * intensity)

        intensity = min(1.0, total / (self.engine.config.max_strength * 0.6))
        return self._mix_colors(self.style.neutral_color, base, 0.22 + 0.48 * intensity)

    def _cell_edge_color(self, coord: HexCoord) -> tuple[float, float, float]:
        if self.selected_coord == coord:
            return self.style.selected_edge
        if self.engine.is_contested(coord):
            return self.style.contested_edge
        return (0.45, 0.45, 0.5)

    def _cell_linewidth(self, coord: HexCoord) -> float:
        if self.selected_coord == coord:
            return 2.4
        if self.engine.is_contested(coord):
            return 1.8
        return 1.0

    @staticmethod
    def _mix_colors(
        color_a: tuple[float, float, float],
        color_b: tuple[float, float, float],
        weight_b: float,
    ) -> tuple[float, float, float]:
        weight_b = max(0.0, min(1.0, weight_b))
        weight_a = 1.0 - weight_b
        return (
            color_a[0] * weight_a + color_b[0] * weight_b,
            color_a[1] * weight_a + color_b[1] * weight_b,
            color_a[2] * weight_a + color_b[2] * weight_b,
        )


if __name__ == "__main__":
    from faction_expansion.demo import main

    main()
