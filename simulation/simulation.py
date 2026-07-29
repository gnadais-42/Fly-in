from .drone import Drone
from .hub import Hub
from .connection import Connection
from .map import Map
from .aliases import Location
from .pathfinder import PathFinder

class Simulation:
    def __init__(self, n_drones: int, hubs: list[Hub], connections: list[Connection], start: Hub, end: Hub):
        self.n_drones = n_drones
        self.drones: list[Drone] = []
        self.map: Map = Map(hubs, connections, start, end)
        self.moves: dict[Drone, list[Location]] = {}
        self.duration: int = 0
        self.pathfinder: PathFinder = PathFinder(self.map)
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

    def run_turn(self, turn: int) -> str:
        output: list[str] = []
        for drone in self.drones:
            moves = self.moves[drone]
            if turn < len(moves) and moves[turn] is not moves[turn - 1]:
                drone.move_to(moves[turn])
                output.append(f"{drone}-{moves[turn]}")
                moves[turn].increase_drone_count()
                moves[turn - 1].decrease_drone_count()
        return " ".join(output)

    def run_simulation(self) -> None:
        for turn in range(self.duration):
            output = self.run_turn(turn + 1)
            print(output)

    def print_simulation(self) -> None:
        print("Number of drones:", self.n_drones)
        print("Start hub:", self.map.start)
        print("End hub:", self.map.end)
        print("Hubs:", self.map._nodes)
        print("Connections", self.map._edges)