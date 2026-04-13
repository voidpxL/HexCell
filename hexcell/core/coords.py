"""Coordinate helpers for pointy-top axial hex grids."""

from __future__ import annotations

from math import cos, pi, sin, sqrt
from typing import TypeAlias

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


def add_hex(a: HexCoord, b: HexCoord) -> HexCoord:
    return (a[0] + b[0], a[1] + b[1])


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


def axial_to_pixel(
    coord: HexCoord,
    size: float,
    origin: Point2D = (0.0, 0.0),
) -> Point2D:
    q, r = coord
    x = size * sqrt(3) * (q + r / 2.0) + origin[0]
    y = size * 1.5 * r + origin[1]
    return (x, y)


def pixel_to_axial(
    x: float,
    y: float,
    size: float,
    origin: Point2D = (0.0, 0.0),
) -> FloatHexCoord:
    px = x - origin[0]
    py = y - origin[1]
    q = ((sqrt(3) / 3.0) * px - py / 3.0) / size
    r = ((2.0 / 3.0) * py) / size
    return (q, r)


def hex_corners(
    center: Point2D,
    size: float,
) -> list[Point2D]:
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
