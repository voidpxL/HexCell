"""Matplotlib viewer for first-phase hex cellular automata."""

from __future__ import annotations

from dataclasses import dataclass

import matplotlib.pyplot as plt
from matplotlib.patches import Polygon

from hexcell.automata.engine import HexCAEngine
from hexcell.automata.state import CA_IDLE, EDITABLE_STATES, STATE_COLORS, STATE_NAMES
from hexcell.core.coords import HexCoord, hex_round, hex_to_pixel, make_layout, pixel_to_hex, polygon_corners


@dataclass(slots=True)
class CAViewerStyle:
    cell_edgecolor: str = "#6b7280"
    selected_edgecolor: str = "#111827"
    selected_linewidth: float = 2.5
    coord_text_color: str = "#111827"
    info_text_color: str = "#111827"


class HexCAViewer:
    """Interactive viewer for a discrete CA running on a HexWorld."""

    def __init__(
        self,
        engine: HexCAEngine,
        hex_size: float = 1.0,
        origin: tuple[float, float] = (0.0, 0.0),
        show_coords: bool = False,
        style: CAViewerStyle | None = None,
        interval_ms: int = 500,
        available_rules: list | None = None,
    ) -> None:
        self.engine = engine
        self.world = engine.world
        self.layout = make_layout(size=hex_size, origin=origin, orientation="pointy")
        self.show_coords = show_coords
        self.style = style or CAViewerStyle()
        self.interval_ms = interval_ms
        self.available_rules = list(available_rules or [engine.rule])
        self.rule_index = self._find_current_rule_index()

        self.fig = None
        self.ax = None
        self.info_ax = None
        self.selected_coord: HexCoord | None = None
        self.cell_patches: dict[HexCoord, Polygon] = {}
        self.cell_texts = {}
        self.info_text_artist = None
        self.playing = False
        self.timer = None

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
        self.cell_texts.clear()

        for coord in self.world.all_coords():
            patch = Polygon(
                polygon_corners(coord, self.layout),
                closed=True,
                facecolor=self._state_color(coord),
                edgecolor=self.style.cell_edgecolor,
                linewidth=1.0,
            )
            self.ax.add_patch(patch)
            self.cell_patches[coord] = patch

            if self.show_coords:
                center = hex_to_pixel(coord, self.layout)
                self.cell_texts[coord] = self.ax.text(
                    center[0],
                    center[1],
                    f"{coord}",
                    ha="center",
                    va="center",
                    fontsize=7,
                    color=self.style.coord_text_color,
                )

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

        previous = self.selected_coord
        self.selected_coord = coord

        if previous in self.cell_patches:
            self.cell_patches[previous].set_edgecolor(self.style.cell_edgecolor)
            self.cell_patches[previous].set_linewidth(1.0)
        if coord in self.cell_patches:
            self.cell_patches[coord].set_edgecolor(self.style.selected_edgecolor)
            self.cell_patches[coord].set_linewidth(self.style.selected_linewidth)

        self._refresh_info_panel()
        self._refresh_status()
        self._request_draw()

    def step(self) -> None:
        self.engine.step()
        self._refresh_state_colors()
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

    def cycle_rule(self, step: int = 1) -> None:
        if not self.available_rules:
            return
        self.rule_index = (self.rule_index + step) % len(self.available_rules)
        self.engine.set_rule(self.available_rules[self.rule_index])
        self._refresh_info_panel()
        self._refresh_status()
        self._request_draw()

    def adjust_rule_parameter(self, delta: int) -> None:
        changed = self.engine.rule.adjust_primary_parameter(delta)
        if not changed:
            return
        self._refresh_info_panel()
        self._refresh_status()
        self._request_draw()

    def set_selected_state(self, state_id: int) -> None:
        if self.selected_coord is None:
            return
        self.engine.set_state(self.selected_coord, state_id)
        self._refresh_state_colors()
        self._refresh_info_panel()
        self._request_draw()

    def clear(self) -> None:
        self.engine.clear()
        self._refresh_state_colors()
        self._refresh_info_panel()
        self._refresh_status()
        self._request_draw()

    def reset(self) -> None:
        self.engine.reset()
        self._refresh_state_colors()
        self._refresh_info_panel()
        self._refresh_status()
        self._request_draw()

    def randomize(self) -> None:
        self.engine.randomize()
        self._refresh_state_colors()
        self._refresh_info_panel()
        self._refresh_status()
        self._request_draw()

    def _state_color(self, coord: HexCoord) -> str:
        state_id = self.engine.get_state(coord)
        return STATE_COLORS.get(state_id, STATE_COLORS[CA_IDLE])

    def _refresh_state_colors(self) -> None:
        for coord, patch in self.cell_patches.items():
            patch.set_facecolor(self._state_color(coord))

    def _refresh_info_panel(self) -> None:
        if self.info_ax is None:
            return
        self.info_ax.clear()
        self.info_ax.axis("off")

        counts = self.engine.state_counts()
        lines = [
            "Hex CA Viewer",
            "",
            f"step: {self.engine.step_index}",
            f"playing: {self.playing}",
            f"rule: {self.engine.rule_name()}",
            "",
            "rule params:",
        ]
        params = self.engine.rule_parameters()
        if params:
            for key, value in params.items():
                lines.append(f"  {key}: {value}")
        else:
            lines.append("  none")

        lines.extend(
            [
                "",
                f"rule info: {self.engine.rule_description()}",
                "",
                "counts:",
            ]
        )
        for state_id in EDITABLE_STATES:
            lines.append(f"  {STATE_NAMES[state_id]}: {counts.get(state_id, 0)}")

        lines.extend(["", "selected:"])
        if self.selected_coord is None:
            lines.append("  none")
        else:
            state_id = self.engine.get_state(self.selected_coord)
            lines.append(f"  coord: {self.selected_coord}")
            lines.append(f"  state: {state_id} ({STATE_NAMES[state_id]})")
            lines.append(f"  neighbors: {len(self.world.neighbors(self.selected_coord))}")

        lines.extend(
            [
                "",
                "controls:",
                "  left click: select",
                "  space: step",
                "  p: play/pause",
                "  m: next rule",
                "  [ ]: rule param -/+",
                "  c: clear",
                "  r: randomize",
                "  t: reset",
                "  0/1/2/3: set state",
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
        if self.ax is None or self.fig is None:
            return
        selected_text = "None" if self.selected_coord is None else str(self.selected_coord)
        title = (
            f"Hex CA Viewer | Step: {self.engine.step_index} | "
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
            print(f"Selected coord: {coord}, state={self.engine.get_state(coord)}")
            self.select_coord(coord)

    def _on_key_press(self, event) -> None:
        if event.key == " ":
            self.step()
        elif event.key == "p":
            self.toggle_play()
        elif event.key == "m":
            self.cycle_rule()
        elif event.key == "[":
            self.adjust_rule_parameter(-1)
        elif event.key == "]":
            self.adjust_rule_parameter(1)
        elif event.key == "c":
            self.clear()
        elif event.key == "r":
            self.randomize()
        elif event.key == "t":
            self.reset()
        elif event.key in {"0", "1", "2", "3"}:
            self.set_selected_state(int(event.key))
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
        xs = [item[0] for item in centers]
        ys = [item[1] for item in centers]
        margin = self.layout.size[0] * 2.0
        self.ax.set_xlim(min(xs) - margin, max(xs) + margin)
        self.ax.set_ylim(min(ys) - margin, max(ys) + margin)

    def _find_current_rule_index(self) -> int:
        for index, rule in enumerate(self.available_rules):
            if rule is self.engine.rule:
                return index
        return 0
