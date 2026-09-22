from __future__ import annotations
from .graph import Node
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .connection import Connection


class Hub(Node["Hub", "Connection"]):
    count: int = 0

    def __init__(self, name: str,
                 attributes: dict[str, Any]):
        super().__init__()

        self._name: str = name
        self._coordinates: tuple[int, int] = attributes["coordinates"]
        self._color: str = attributes["color"]
        self._type: str = attributes["zone"]
        self._capacity: int | None = attributes["max_drones"]
        self._drones: int = 0

        Hub.count += 1

    @property
    def name(self) -> str:
        return self._name

    @property
    def capacity(self) -> int | None:
        return self._capacity

    @property
    def coordinates(self) -> tuple[int, int]:
        return self._coordinates

    @property
    def color(self) -> str:
        return self._color

    @property
    def type(self) -> str:
        return self._type

    def is_priority(self) -> bool:
        return self.type == "priority"

    def is_restricted(self) -> bool:
        return self.type == "restricted"

    def is_blocked(self) -> bool:
        return self._type == "blocked"

    def get_connection(self, hub: "Hub") -> "Connection":
        if self._edges.get(hub) is None:
            raise ValueError(f"{hub} does not connect to {self}")
        return self._edges[hub]

    def increase_drone_count(self) -> None:
        self._drones += 1

    def decrease_drone_count(self) -> None:
        self._drones -= 1

    def info(self) -> list[str]:
        capacity = self.capacity
        return [f"Name: {self.name}",
                f"Type: {self.type}",
                f"Coordinates: {self.coordinates}",
                ("Capacity:" +
                 f"{capacity if capacity is not None else 'Infinite'}"),
                f"Number of drones: {self._drones}"]

    def __str__(self) -> str:
        return self._name

    def __repr__(self) -> str:
        return self._name
