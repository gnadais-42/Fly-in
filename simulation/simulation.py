"""Simulation planning and turn-by-turn replay."""

from .drone import Drone
from .hub import Hub
from .connection import Connection
from .map import Map
from .aliases import Location
from .pathfinder import PathFinder


class Simulation:
    """Plan and replay the flight of every drone."""

    def __init__(self, n_drones: int, hubs: list[Hub],
                 connections: list[Connection], start: Hub, end: Hub):
        """Create a simulation with every drone at the start.

        Args:
            n_drones: Number of drones to route.
            hubs: Every hub of the map.
            connections: Every connection of the map.
            start: The start hub.
            end: The end hub.
        """
        self.n_drones = n_drones
        self.drones: list[Drone] = []
        self.map: Map = Map(hubs, connections, start, end)
        self.moves: dict[Drone, list[Location]] = {}
        self.duration: int = 0
        self.pathfinder: PathFinder = PathFinder(self.map)
        self.current_turn: int = 0
        self.prepared: bool = False
        self.solvable: bool = self.map.is_solvable()
        for i in range(n_drones):
            drone = Drone(start, f"D{i + 1}")
            self.drones.append(drone)
            self.moves[drone] = [start]

    def prepare_simulation(self) -> None:
        """Compute and reserve a path for every drone."""
        if not self.solvable:
            self.prepared = True
            return
        for drone in self.drones:
            path = self.pathfinder.find_path()
            if len(path) == 0:
                raise RuntimeError(f"No path found for drone {drone}")
            self.pathfinder.reserve_path(path)
            self.moves[drone] = path
            if len(path) - 1 > self.duration:
                self.duration = len(path) - 1
        self.map.start._drones = self.n_drones
        self.prepared = True

    def advance_turn(self) -> None:
        """Move every drone one turn forward."""
        if self.current_turn >= self.duration:
            return

        self.current_turn += 1

        for drone in self.drones:
            moves = self.moves[drone]
            if (self.current_turn < len(moves) and moves[self.current_turn]
                    is not moves[self.current_turn - 1]):
                drone.move_to(moves[self.current_turn])

    def recede_turn(self) -> None:
        """Move every drone one turn back."""
        if self.current_turn <= 0:
            return

        self.current_turn -= 1

        for drone in self.drones:
            moves = self.moves[drone]
            if (self.current_turn < len(moves) - 1 and moves[self.current_turn]
                    is not moves[self.current_turn + 1]):
                drone.move_to(moves[self.current_turn])

    def get_output(self) -> str:
        """Build the turn-by-turn movement output.

        Returns:
            One line per turn, such as 'D1-roof1 D2-corridorA'.
        """
        output: list[str] = []
        for turn in range(1, self.duration + 1):
            turn_output: list[str] = []

            for drone in self.drones:
                moves = self.moves[drone]
                if turn < len(moves) and moves[turn] is not moves[turn - 1]:
                    turn_output.append(f"{drone}-{moves[turn]}")

            output.append(" ".join(turn_output))

        return "\n".join(output)

    def reset(self) -> None:
        """Send every drone back to the start."""
        for drone in self.drones:
            drone.move_to(self.map.start)

        self.current_turn = 0

    def print_simulation(self) -> None:
        """Print a summary of the map, for debugging."""
        print("Number of drones:", self.n_drones)
        print("Start hub:", self.map.start)
        print("End hub:", self.map.end)
        print("Hubs:", self.map._nodes)
        print("Connections", self.map._edges)
