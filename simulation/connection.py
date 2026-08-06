from .hub import Hub
from .graph import Edge


class Connection(Edge[Hub]):
    def __init__(self, hub1: Hub, hub2: Hub, capacity: int):
        super().__init__(hub1, hub2)

        self._name = f"{hub1}-{hub2}"
        self._capacity = capacity
        self._drones: int = 0
        self._coordinates: tuple[float, float] = self._get_coordinates()

    def _get_coordinates(self) -> tuple[float, float]:
        x1, y1 = self.n1.coordinates
        x2, y2 = self.n2.coordinates

        return ((x1 + x2) / 2, (y1 + y2) / 2)

    @property
    def coordinates(self) -> tuple[float, float]:
        return self._coordinates

    @property
    def capacity(self) -> int:
        return self._capacity

    def __str__(self) -> str:
        return f"{self.n1}-{self.n2}"

    """ def other(self, hub: Hub) -> Hub:
        if hub == self.n1:
            return self.hub2
        elif hub == self.n2:
            return self.hub1
        else:
            raise ValueError(f"Node {hub} not in connection {self}") """

    def increase_drone_count(self) -> None:
        self._drones += 1

    def decrease_drone_count(self) -> None:
        self._drones -= 1

    def __repr__(self) -> str:
        return self._name
