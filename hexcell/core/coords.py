"""Coordinate helpers for axial hex grids."""

from __future__ import annotations

from dataclasses import dataclass
from math import cos, pi, sin, sqrt
from typing import Literal, TypeAlias

HexCoord: TypeAlias = tuple[int, int]
FloatHexCoord: TypeAlias = tuple[float, float]
CubeCoord: TypeAlias = tuple[int, int, int]
FloatCubeCoord: TypeAlias = tuple[float, float, float]
Point2D: TypeAlias = tuple[float, float]

HEX_DIRECTIONS: tuple[HexCoord, ...] = (
    (1, 0),
    (1, -1),
    (0, -1),
    (-1, 0),
    (-1, 1),
    (0, 1),
)

HEX_DIAGONALS: tuple[HexCoord, ...] = (
    (2, -1),
    (1, -2),
    (-1, -1),
    (-2, 1),
    (-1, 2),
    (1, 1),
)


@dataclass(frozen=True, slots=True)
class Orientation:
    f0: float
    f1: float
    f2: float
    f3: float
    b0: float
    b1: float
    b2: float
    b3: float
    start_angle: float


@dataclass(frozen=True, slots=True)
class Layout:
    orientation: Orientation
    size: Point2D
    origin: Point2D = (0.0, 0.0)


POINTY_ORIENTATION = Orientation(
    sqrt(3.0),
    sqrt(3.0) / 2.0,
    0.0,
    3.0 / 2.0,
    sqrt(3.0) / 3.0,
    -1.0 / 3.0,
    0.0,
    2.0 / 3.0,
    0.5,
)

FLAT_ORIENTATION = Orientation(
    3.0 / 2.0,
    0.0,
    sqrt(3.0) / 2.0,
    sqrt(3.0),
    2.0 / 3.0,
    0.0,
    -1.0 / 3.0,
    sqrt(3.0) / 3.0,
    0.0,
)


def make_layout(
    size: float | Point2D,
    origin: Point2D = (0.0, 0.0),
    orientation: Literal["pointy", "flat"] = "pointy",
) -> Layout:
    size_xy = (float(size), float(size)) if isinstance(size, (int, float)) else size
    selected_orientation = POINTY_ORIENTATION if orientation == "pointy" else FLAT_ORIENTATION
    return Layout(orientation=selected_orientation, size=size_xy, origin=origin)


def add_hex(a: HexCoord, b: HexCoord) -> HexCoord:
    return (a[0] + b[0], a[1] + b[1])


def subtract_hex(a: HexCoord, b: HexCoord) -> HexCoord:
    return (a[0] - b[0], a[1] - b[1])


def scale_hex(coord: HexCoord, factor: int) -> HexCoord:
    return (coord[0] * factor, coord[1] * factor)


def axial_to_cube(coord: HexCoord) -> CubeCoord:
    q, r = coord
    x = q
    z = r
    y = -x - z
    return (x, y, z)


def cube_to_axial(coord: CubeCoord) -> HexCoord:
    x, _, z = coord
    return (x, z)


def cube_round(coord: FloatCubeCoord) -> CubeCoord:
    rx = round(coord[0])
    ry = round(coord[1])
    rz = round(coord[2])

    dx = abs(rx - coord[0])
    dy = abs(ry - coord[1])
    dz = abs(rz - coord[2])

    if dx > dy and dx > dz:
        rx = -ry - rz
    elif dy > dz:
        ry = -rx - rz
    else:
        rz = -rx - ry

    return (int(rx), int(ry), int(rz))


def hex_round(coord: FloatHexCoord) -> HexCoord:
    q, r = coord
    return cube_to_axial(cube_round((q, -q - r, r)))


def hex_neighbor(coord: HexCoord, direction: int) -> HexCoord:
    return add_hex(coord, HEX_DIRECTIONS[direction % len(HEX_DIRECTIONS)])


def hex_diagonal_neighbor(coord: HexCoord, direction: int) -> HexCoord:
    return add_hex(coord, HEX_DIAGONALS[direction % len(HEX_DIAGONALS)])


def hex_distance(a: HexCoord, b: HexCoord) -> int:
    ax, ay, az = axial_to_cube(a)
    bx, by, bz = axial_to_cube(b)
    return max(abs(ax - bx), abs(ay - by), abs(az - bz))


def hex_range(center: HexCoord, radius: int) -> list[HexCoord]:
    if radius < 0:
        raise ValueError("radius must be non-negative")

    results: list[HexCoord] = []
    cq, cr = center
    for dq in range(-radius, radius + 1):
        min_dr = max(-radius, -dq - radius)
        max_dr = min(radius, -dq + radius)
        for dr in range(min_dr, max_dr + 1):
            results.append((cq + dq, cr + dr))
    return results


def hex_ring(center: HexCoord, radius: int) -> list[HexCoord]:
    if radius < 0:
        raise ValueError("radius must be non-negative")
    if radius == 0:
        return [center]

    results: list[HexCoord] = []
    current = add_hex(center, scale_hex(HEX_DIRECTIONS[4], radius))
    for direction in range(6):
        for _ in range(radius):
            results.append(current)
            current = hex_neighbor(current, direction)
    return results


def hex_spiral(center: HexCoord, radius: int) -> list[HexCoord]:
    if radius < 0:
        raise ValueError("radius must be non-negative")

    results = [center]
    for current_radius in range(1, radius + 1):
        results.extend(hex_ring(center, current_radius))
    return results


def hex_rotate_left(coord: HexCoord, steps: int = 1, center: HexCoord = (0, 0)) -> HexCoord:
    q, r, s = axial_to_cube(subtract_hex(coord, center))
    steps = steps % 6
    for _ in range(steps):
        q, r, s = (-s, -q, -r)
    return add_hex(cube_to_axial((q, r, s)), center)


def hex_rotate_right(coord: HexCoord, steps: int = 1, center: HexCoord = (0, 0)) -> HexCoord:
    q, r, s = axial_to_cube(subtract_hex(coord, center))
    steps = steps % 6
    for _ in range(steps):
        q, r, s = (-r, -s, -q)
    return add_hex(cube_to_axial((q, r, s)), center)


def hex_lerp(a: HexCoord, b: HexCoord, t: float) -> FloatHexCoord:
    return (
        a[0] * (1.0 - t) + b[0] * t,
        a[1] * (1.0 - t) + b[1] * t,
    )


def hex_linedraw(a: HexCoord, b: HexCoord) -> list[HexCoord]:
    distance = hex_distance(a, b)
    if distance == 0:
        return [a]

    # A tiny nudge keeps rounding deterministic on line boundaries.
    a_cube = axial_to_cube(a)
    b_cube = axial_to_cube(b)
    a_nudge = (a_cube[0] + 1e-6, a_cube[1] + 1e-6, a_cube[2] - 2e-6)
    b_nudge = (b_cube[0] + 1e-6, b_cube[1] + 1e-6, b_cube[2] - 2e-6)
    step = 1.0 / max(distance, 1)
    return [
        cube_to_axial(
            cube_round(
                (
                    a_nudge[0] * (1.0 - step * index) + b_nudge[0] * (step * index),
                    a_nudge[1] * (1.0 - step * index) + b_nudge[1] * (step * index),
                    a_nudge[2] * (1.0 - step * index) + b_nudge[2] * (step * index),
                )
            )
        )
        for index in range(distance + 1)
    ]


def hex_to_pixel(coord: HexCoord, layout: Layout) -> Point2D:
    orientation = layout.orientation
    x = (orientation.f0 * coord[0] + orientation.f1 * coord[1]) * layout.size[0]
    y = (orientation.f2 * coord[0] + orientation.f3 * coord[1]) * layout.size[1]
    return (x + layout.origin[0], y + layout.origin[1])


def axial_to_pixel(
    coord: HexCoord,
    size: float,
    origin: Point2D = (0.0, 0.0),
) -> Point2D:
    return hex_to_pixel(coord, make_layout(size=size, origin=origin, orientation="pointy"))


def pixel_to_hex(point: Point2D, layout: Layout) -> FloatHexCoord:
    orientation = layout.orientation
    normalized_x = (point[0] - layout.origin[0]) / layout.size[0]
    normalized_y = (point[1] - layout.origin[1]) / layout.size[1]
    q = orientation.b0 * normalized_x + orientation.b1 * normalized_y
    r = orientation.b2 * normalized_x + orientation.b3 * normalized_y
    return (q, r)


def pixel_to_axial(
    x: float,
    y: float,
    size: float,
    origin: Point2D = (0.0, 0.0),
) -> FloatHexCoord:
    return pixel_to_hex((x, y), make_layout(size=size, origin=origin, orientation="pointy"))


def polygon_corners(coord: HexCoord, layout: Layout) -> list[Point2D]:
    center = hex_to_pixel(coord, layout)
    corners: list[Point2D] = []
    for index in range(6):
        angle = 2.0 * pi * (layout.orientation.start_angle - index) / 6.0
        corners.append(
            (
                center[0] + layout.size[0] * cos(angle),
                center[1] + layout.size[1] * sin(angle),
            )
        )
    return corners


def hex_corners(
    center: Point2D,
    size: float,
) -> list[Point2D]:
    """Backward-compatible helper for pointy-top polygons around a known center."""
    corners: list[Point2D] = []
    for index in range(6):
        angle = pi / 180.0 * (60.0 * index - 30.0)
        corners.append(
            (
                center[0] + size * cos(angle),
                center[1] + size * sin(angle),
            )
        )
    return corners
