#!/usr/bin/env python3
"""Entry point of the Fly-in drone routing program."""

import sys

from application import Application
from parser import Parser


def main() -> int:
    """Start the Fly-in application.

    With a map file argument, the map is parsed and solved, its
    turn-by-turn output is printed, and the viewer opens on it. With no
    argument, the viewer opens on the main menu.

    Returns:
        The exit status: 0 on success, 1 on error.
    """
    if len(sys.argv) > 2:
        print(f"Usage: {sys.argv[0]} [map_file]")
        return 1

    if len(sys.argv) == 1:
        Application().run()
        return 0

    parser = Parser()
    if parser.parse_file(sys.argv[1]) != 0:
        return 1
    sim = parser.get_simulation()
    if sim is None:
        return 1
    if not sim.solvable:
        print(f"Map {sys.argv[1]} is unsolvable: no path connects "
              f"'{sim.map.start}' to '{sim.map.end}'")
        return 1

    sim.prepare_simulation()
    print(sim.get_output())
    print(f"Total turns: {sim.duration}")

    app = Application()
    app.go_to_simulation(sim)
    app.run()
    return 0


if __name__ == "__main__":
    sys.exit(main())
