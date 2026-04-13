"""Matplotlib renderer for first-stage hex world validation."""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, pi, sin

import matplotlib.pyplot as plt
from matplotlib.patches import Circle, Polygon

from hexcell.core.coords import HexCoord, axial_to_pixel, hex_corners, hex_round, pixel_to_axial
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

        self.fig = None
        self.ax = None
        self.selected_coord: HexCoord | None = None
        self.cell_patches: dict[HexCoord, Polygon] = {}
        self.object_artists: list[Circle] = []

    def draw(self) -> tuple[plt.Figure, plt.Axes]:
        self.fig, self.ax = plt.subplots(figsize=(9, 8))
        self.ax.set_aspect("equal")
        self.ax.axis("off")
        self.cell_patches.clear()
        self.object_artists.clear()

        self._draw_cells()
        self._draw_objects()
        self._set_status()
        self._autoscale()
        self.fig.canvas.mpl_connect("button_press_event", self._on_click)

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

        self._set_status()
        if self.fig is not None:
            self.fig.canvas.draw_idle()

    def _draw_cells(self) -> None:
        assert self.ax is not None
        for coord in self.world.all_coords():
            center = axial_to_pixel(coord, self.hex_size, self.origin)
            polygon = Polygon(
                hex_corners(center, self.hex_size),
                closed=True,
                facecolor=self.style.cell_facecolor,
                edgecolor=self.style.cell_edgecolor,
                linewidth=1.0,
            )
            self.ax.add_patch(polygon)
            self.cell_patches[coord] = polygon

            if self.show_coords:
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

            center_x, center_y = axial_to_pixel(coord, self.hex_size, self.origin)
            offsets = self._marker_offsets(len(objects))
            for index, obj in enumerate(objects):
                dx, dy = offsets[index]
                color = self.style.object_palette[index % len(self.style.object_palette)]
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

        fractional = pixel_to_axial(
            event.xdata,
            event.ydata,
            size=self.hex_size,
            origin=self.origin,
        )
        coord = hex_round(fractional)
        if self.world.has_cell(coord):
            print(f"Selected coord: {coord}")
            self.select_coord(coord)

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

        if self.selected_coord is None:
            text = "HexCell Demo | Selected: None"
        else:
            text = f"HexCell Demo | Selected: {self.selected_coord}"

        self.ax.set_title(text)
        manager = getattr(self.fig.canvas, "manager", None)
        if manager is not None and hasattr(manager, "set_window_title"):
            manager.set_window_title(text)

    def _autoscale(self) -> None:
        assert self.ax is not None
        centers = [
            axial_to_pixel(coord, self.hex_size, self.origin)
            for coord in self.world.all_coords()
        ]
        xs = [point[0] for point in centers]
        ys = [point[1] for point in centers]
        margin = self.hex_size * 2.0
        self.ax.set_xlim(min(xs) - margin, max(xs) + margin)
        self.ax.set_ylim(min(ys) - margin, max(ys) + margin)

    def _marker_offsets(self, count: int) -> list[tuple[float, float]]:
        if count <= 1:
            return [(0.0, 0.0)]

        radius = self.hex_size * 0.25
        offsets: list[tuple[float, float]] = []
        for index in range(count):
            angle = 2.0 * pi * index / count
            offsets.append((radius * cos(angle), radius * sin(angle)))
        return offsets
