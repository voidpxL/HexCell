"""Matplotlib renderer for first-stage hex world validation."""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, pi, sin

import matplotlib.pyplot as plt
from matplotlib.artist import Artist
from matplotlib.patches import Circle, Polygon

from hexcell.core.coords import HexCoord, hex_round, hex_to_pixel, make_layout, pixel_to_hex, polygon_corners
from hexcell.model.world import HexWorld


@dataclass(slots=True)
class RendererStyle:
    cell_facecolor: str = "#ffffff"
    cell_edgecolor: str = "#6b7280"
    selected_facecolor: str = "#fff7cc"
    selected_edgecolor: str = "#d62728"
    coord_text_color: str = "#111827"
    object_palette: tuple[str, ...] = (
        "#1f77b4",
        "#ff7f0e",
        "#2ca02c",
        "#d62728",
        "#9467bd",
    )
    anchor_edgecolor: str = "#1f77b4"
    info_text_color: str = "#111827"
    line_color: str = "#2a9d8f"
    range_facecolor: str = "#7ccba2"
    ring_edgecolor: str = "#f28e2b"
    neighbor_edgecolor: str = "#4e79a7"


class MatplotlibHexRenderer:
    """Interactive matplotlib renderer used to validate geometry and picking."""

    def __init__(
        self,
        world: HexWorld,
        hex_size: float = 1.0,
        origin: tuple[float, float] = (0.0, 0.0),
        show_coords: bool = True,
        show_objects: bool = True,
        style: RendererStyle | None = None,
    ) -> None:
        self.world = world
        self.hex_size = hex_size
        self.origin = origin
        self.show_coords = show_coords
        self.show_objects = show_objects
        self.style = style or RendererStyle()
        self.layout = make_layout(size=hex_size, origin=origin, orientation="pointy")

        self.fig = None
        self.ax = None
        self.info_ax = None
        self.selected_coord: HexCoord | None = None
        self.anchor_coord: HexCoord | None = None
        self.overlay_radius = 2
        self.overlay_modes: dict[str, bool] = {
            "neighbors": False,
            "ring": False,
            "range": False,
            "line": False,
        }
        self.cell_patches: dict[HexCoord, Polygon] = {}
        self.object_artists: list[Circle] = []
        self.overlay_artists: list[Artist] = []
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
        self.object_artists.clear()
        self.overlay_artists.clear()

        self._draw_cells()
        self._draw_objects()
        self._refresh_overlays()
        self._refresh_info_panel()
        self._set_status()
        self._autoscale()
        self.fig.canvas.mpl_connect("button_press_event", self._on_click)
        self.fig.canvas.mpl_connect("key_press_event", self._on_key_press)

        return self.fig, self.ax

    def show(self) -> None:
        if self.fig is None or self.ax is None:
            self.draw()
        plt.show()

    def select_coord(self, coord: HexCoord | None) -> None:
        if coord is not None and not self.world.has_cell(coord):
            raise ValueError(f"cell {coord} does not exist")

        previous = self.selected_coord
        self.selected_coord = coord

        if previous in self.cell_patches:
            self._style_patch(self.cell_patches[previous], is_selected=False)
        if coord in self.cell_patches:
            self._style_patch(self.cell_patches[coord], is_selected=True)

        self._refresh_overlays()
        self._refresh_info_panel()
        self._set_status()
        if self.fig is not None:
            self.fig.canvas.draw_idle()

    def set_anchor_coord(self, coord: HexCoord | None) -> None:
        if coord is not None and not self.world.has_cell(coord):
            raise ValueError(f"cell {coord} does not exist")
        self.anchor_coord = coord
        self._refresh_overlays()
        self._refresh_info_panel()
        self._set_status()
        if self.fig is not None:
            self.fig.canvas.draw_idle()

    def toggle_overlay(self, name: str) -> None:
        if name not in self.overlay_modes:
            raise ValueError(f"unknown overlay mode: {name}")
        self.overlay_modes[name] = not self.overlay_modes[name]
        self._refresh_overlays()
        self._refresh_info_panel()
        if self.fig is not None:
            self.fig.canvas.draw_idle()

    def set_overlay_radius(self, radius: int) -> None:
        if radius < 0:
            raise ValueError("overlay radius must be non-negative")
        self.overlay_radius = radius
        self._refresh_overlays()
        self._refresh_info_panel()
        if self.fig is not None:
            self.fig.canvas.draw_idle()

    def _draw_cells(self) -> None:
        assert self.ax is not None
        for coord in self.world.all_coords():
            polygon = Polygon(
                polygon_corners(coord, self.layout),
                closed=True,
                facecolor=self.style.cell_facecolor,
                edgecolor=self.style.cell_edgecolor,
                linewidth=1.0,
            )
            self.ax.add_patch(polygon)
            self.cell_patches[coord] = polygon

            if self.show_coords:
                center = self._center(coord)
                self.ax.text(
                    center[0],
                    center[1],
                    f"{coord}",
                    ha="center",
                    va="center",
                    fontsize=8,
                    color=self.style.coord_text_color,
                )

    def _draw_objects(self) -> None:
        assert self.ax is not None
        if not self.show_objects:
            return

        for coord in self.world.all_coords():
            objects = self.world.objects_at(coord)
            if not objects:
                continue

            center_x, center_y = self._center(coord)
            offsets = self._marker_offsets(len(objects))
            for index, obj in enumerate(objects):
                dx, dy = offsets[index]
                color = self._layer_color(obj.layer)
                artist = Circle(
                    (center_x + dx, center_y + dy),
                    radius=self.hex_size * 0.15,
                    facecolor=color,
                    edgecolor="black",
                    linewidth=0.5,
                    alpha=0.9,
                )
                self.ax.add_patch(artist)
                self.object_artists.append(artist)

    def _on_click(self, event) -> None:
        if self.ax is None or event.inaxes != self.ax:
            return
        if event.xdata is None or event.ydata is None:
            return

        fractional = pixel_to_hex((event.xdata, event.ydata), self.layout)
        coord = hex_round(fractional)
        if event.button == 1 and self.world.has_cell(coord):
            print(f"Selected coord: {coord}")
            self.select_coord(coord)
        elif event.button == 3 and self.world.has_cell(coord):
            anchor = None if coord == self.anchor_coord else coord
            print(f"Anchor coord: {anchor}")
            self.set_anchor_coord(anchor)

    def _on_key_press(self, event) -> None:
        if event.key == "n":
            self.toggle_overlay("neighbors")
        elif event.key == "r":
            self.toggle_overlay("ring")
        elif event.key == "g":
            self.toggle_overlay("range")
        elif event.key == "l":
            self.toggle_overlay("line")
        elif event.key == "]":
            self.set_overlay_radius(self.overlay_radius + 1)
        elif event.key == "[":
            self.set_overlay_radius(max(0, self.overlay_radius - 1))
        elif event.key == "escape":
            self.set_anchor_coord(None)

    def _style_patch(self, patch: Polygon, is_selected: bool) -> None:
        if is_selected:
            patch.set_facecolor(self.style.selected_facecolor)
            patch.set_edgecolor(self.style.selected_edgecolor)
            patch.set_linewidth(2.5)
        else:
            patch.set_facecolor(self.style.cell_facecolor)
            patch.set_edgecolor(self.style.cell_edgecolor)
            patch.set_linewidth(1.0)

    def _set_status(self) -> None:
        if self.fig is None or self.ax is None:
            return

        text = (
            f"HexCell Explorer | Selected: {self.selected_coord} | "
            f"Anchor: {self.anchor_coord} | Radius: {self.overlay_radius}"
        )

        self.ax.set_title(text)
        manager = getattr(self.fig.canvas, "manager", None)
        if manager is not None and hasattr(manager, "set_window_title"):
            manager.set_window_title(text)

    def _autoscale(self) -> None:
        assert self.ax is not None
        centers = [self._center(coord) for coord in self.world.all_coords()]
        xs = [point[0] for point in centers]
        ys = [point[1] for point in centers]
        margin = self.hex_size * 2.0
        self.ax.set_xlim(min(xs) - margin, max(xs) + margin)
        self.ax.set_ylim(min(ys) - margin, max(ys) + margin)

    def _marker_offsets(self, count: int) -> list[tuple[float, float]]:
        if count <= 1:
            return [(0.0, 0.0)]

        radius = self.hex_size * 0.25
        return self._circle_offsets(count, radius)

    def _refresh_overlays(self) -> None:
        for artist in self.overlay_artists:
            artist.remove()
        self.overlay_artists.clear()

        if self.ax is None:
            return

        if self.anchor_coord is not None:
            self._add_outline(self.anchor_coord, self.style.anchor_edgecolor, 2.0, "--")

        if self.selected_coord is None:
            return

        if self.overlay_modes["range"]:
            for coord in self.world.spiral(self.selected_coord, self.overlay_radius):
                self._add_polygon_overlay(coord, facecolor=self.style.range_facecolor, alpha=0.18)

        if self.overlay_modes["ring"] and self.overlay_radius > 0:
            for coord in self.world.ring(self.selected_coord, self.overlay_radius):
                self._add_outline(coord, self.style.ring_edgecolor, 2.0, "-.")

        if self.overlay_modes["neighbors"]:
            for coord in self.world.neighbors(self.selected_coord):
                self._add_outline(coord, self.style.neighbor_edgecolor, 2.0, ":")

        if self.overlay_modes["line"] and self.anchor_coord is not None:
            path = self.world.line(self.anchor_coord, self.selected_coord)
            for coord in path:
                self._add_outline(coord, self.style.line_color, 2.4, "-")

    def _refresh_info_panel(self) -> None:
        if self.info_ax is None:
            return

        self.info_ax.clear()
        self.info_ax.axis("off")
        lines = [
            "HexCell Explorer",
            "",
            f"selected: {self.selected_coord}",
            f"anchor: {self.anchor_coord}",
            f"radius: {self.overlay_radius}",
            "",
            "overlays:",
        ]
        for name in ("neighbors", "ring", "range", "line"):
            lines.append(f"  {name}: {'on' if self.overlay_modes[name] else 'off'}")

        lines.extend(["", "layers:"])
        layer_names = self.world.layer_names()
        if layer_names:
            for layer in layer_names:
                lines.append(f"  {layer}")
        else:
            lines.append("  none")

        lines.extend(["", "selected cell:"])
        if self.selected_coord is None:
            lines.append("  none")
        else:
            info = self.world.cell_info(self.selected_coord)
            lines.append(f"  coord: {info['coord']}")
            lines.append(f"  attrs: {len(info['attrs'])}")
            lines.append(f"  state: {len(info['state'])}")
            if info["layers"]:
                lines.append("  objects:")
                for layer_name, ids in info["layers"].items():
                    lines.append(f"    {layer_name}: {', '.join(ids)}")
            else:
                lines.append("  objects: none")

        lines.extend(
            [
                "",
                "controls:",
                "  left click: select",
                "  right click: anchor",
                "  n/r/g/l: overlays",
                "  [ ]: radius -/+",
                "  esc: clear anchor",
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

    def _add_polygon_overlay(
        self,
        coord: HexCoord,
        facecolor: str = "#000000",
        edgecolor: str | None = None,
        linewidth: float = 1.0,
        alpha: float = 0.2,
        linestyle: str = "-",
    ) -> None:
        assert self.ax is not None
        patch = Polygon(
            polygon_corners(coord, self.layout),
            closed=True,
            facecolor=facecolor,
            edgecolor=edgecolor or facecolor,
            linewidth=linewidth,
            linestyle=linestyle,
            alpha=alpha,
        )
        self.ax.add_patch(patch)
        self.overlay_artists.append(patch)

    def _add_outline(
        self,
        coord: HexCoord,
        edgecolor: str,
        linewidth: float,
        linestyle: str,
    ) -> None:
        self._add_polygon_overlay(
            coord,
            facecolor="none",
            edgecolor=edgecolor,
            linewidth=linewidth,
            alpha=1.0,
            linestyle=linestyle,
        )

    def _center(self, coord: HexCoord) -> tuple[float, float]:
        return hex_to_pixel(coord, self.layout)

    def _layer_color(self, layer_name: str) -> str:
        layer_names = self.world.layer_names()
        if not layer_names:
            return self.style.object_palette[0]
        index = layer_names.index(layer_name)
        return self.style.object_palette[index % len(self.style.object_palette)]

    def _circle_offsets(self, count: int, radius: float) -> list[tuple[float, float]]:
        if count <= 1:
            return [(0.0, 0.0)]
        return [
            (
                radius * cos(2.0 * pi * index / count),
                radius * sin(2.0 * pi * index / count),
            )
            for index in range(count)
        ]
