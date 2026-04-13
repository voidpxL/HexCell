"""First-stage demo for hex grid modeling and matplotlib visualization."""

from __future__ import annotations

import matplotlib.pyplot as plt

from hexcell.model.obj import HexObject
from hexcell.model.world import HexWorld
from hexcell.render.mpl_renderer import MatplotlibHexRenderer


def build_demo_world(radius: int = 3) -> HexWorld:
    world = HexWorld.from_hexagon(radius=radius)

    world.set_cell_attr((0, 0), "terrain", "origin")
    world.set_cell_state((0, 0), "energy", 1.0)

    world.add_object(
        HexObject(id="uav_001", type="uav", layer="unit", state={"status": "idle"}),
        (0, 0),
    )
    world.add_object(
        HexObject(id="sensor_001", type="sensor", layer="structure", state={"active": True}),
        (1, -1),
    )
    world.add_object(
        HexObject(id="marker_001", type="marker", layer="marker", state={"label": "A"}),
        (-1, 1),
    )
    return world


def main() -> None:
    world = build_demo_world(radius=3)
    renderer = MatplotlibHexRenderer(
        world=world,
        hex_size=1.0,
        show_coords=True,
        show_objects=True,
    )
    renderer.draw()
    renderer.select_coord((0, 0))
    renderer.set_anchor_coord((2, -1))
    renderer.toggle_overlay("neighbors")
    renderer.toggle_overlay("line")
    plt.show()


if __name__ == "__main__":
    main()
