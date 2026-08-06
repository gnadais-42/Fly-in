from .drone import Drone
from .hub import Hub
from .connection import Connection
from .map import Map
from .aliases import Location
from .pathfinder import PathFinder


class Simulation:
    def __init__(self, n_drones: int, hubs: list[Hub],
                 connections: list[Connection], start: Hub, end: Hub):
        self.n_drones = n_drones
        self.drones: list[Drone] = []
        self.map: Map = Map(hubs, connections, start, end)
        self.moves: dict[Drone, list[Location]] = {}
        self.duration: int = 0
        self.pathfinder: PathFinder = PathFinder(self.map)
        self.current_turn: int = 0
        self.prepared: bool = False
        for i in range(n_drones):
            drone = Drone(start, f"D{i + 1}")
            self.drones.append(drone)
            self.moves[drone] = [start]

    def prepare_simulation(self) -> None:
        for drone in self.drones:
            path = self.pathfinder.find_path()
            self.pathfinder.reserve_path(path)
            self.moves[drone] = path
            if len(path) - 1 > self.duration:
                self.duration = len(path) - 1
        self.map.start._drones = self.n_drones
        self.prepared = True

    def advance_turn(self) -> None:
        if self.current_turn >= self.duration:
            return

        self.current_turn += 1

        for drone in self.drones:
            moves = self.moves[drone]
            if (self.current_turn < len(moves) and moves[self.current_turn]
                    is not moves[self.current_turn - 1]):
                drone.move_to(moves[self.current_turn])

    def recede_turn(self) -> None:
        if self.current_turn <= 0:
            return

        self.current_turn -= 1

        for drone in self.drones:
            moves = self.moves[drone]
            if (self.current_turn < len(moves) - 1 and moves[self.current_turn]
                    is not moves[self.current_turn + 1]):
                drone.move_to(moves[self.current_turn])

    def get_output(self) -> str:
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
        for drone in self.drones:
            drone.move_to(self.map.start)

        self.current_turn = 0

    def print_simulation(self) -> None:
        print("Number of drones:", self.n_drones)
        print("Start hub:", self.map.start)
        print("End hub:", self.map.end)
        print("Hubs:", self.map._nodes)
        print("Connections", self.map._edges)
