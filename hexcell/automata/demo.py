"""Demo entry point for the first-phase discrete hex cellular automaton."""

from __future__ import annotations

from hexcell.automata.engine import HexCAEngine
from hexcell.automata.rules import default_rule_set
from hexcell.automata.viewer import HexCAViewer
from hexcell.model.world import HexWorld


def build_ca_demo_engine(radius: int = 4) -> tuple[HexCAEngine, list]:
    world = HexWorld.from_hexagon(radius=radius)
    rules = default_rule_set()
    engine = HexCAEngine(world=world, rule=rules[0])
    engine.seed_cells([(0, 0), (1, -1), (-1, 1)], update_initial=True)
    return engine, rules


def main() -> None:
    engine, rules = build_ca_demo_engine(radius=4)
    viewer = HexCAViewer(
        engine=engine,
        hex_size=1.0,
        show_coords=False,
        interval_ms=450,
        available_rules=rules,
    )
    viewer.draw()
    viewer.select_coord((0, 0))
    viewer.show()


if __name__ == "__main__":
    main()
