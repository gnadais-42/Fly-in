"""Hub (zone) model."""

from __future__ import annotations
from .graph import Node
from typing import TYPE_CHECKING, Any

if TYPE_CHECKING:
    from .connection import Connection


class Hub(Node["Hub", "Connection"]):
    """A zone of the map that drones fly through."""

    count: int = 0

    def __init__(self, name: str,
                 attributes: dict[str, Any]):
        """Create a hub from its parsed attributes.

        Args:
            name: Unique name of the hub.
            attributes: Parsed hub attributes (coordinates, color, zone,
                max_drones).
        """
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
        """Return the hub name.

        Returns:
            The name.
        """
        return self._name

    @property
    def capacity(self) -> int | None:
        """Return the maximum number of drones, or None if unlimited.

        Returns:
            The capacity.
        """
        return self._capacity

    @property
    def coordinates(self) -> tuple[int, int]:
        """Return the hub coordinates.

        Returns:
            The (x, y) coordinates.
        """
        return self._coordinates

    @property
    def color(self) -> str:
        """Return the color name of the hub.

        Returns:
            The color name.
        """
        return self._color

    @property
    def type(self) -> str:
        """Return the zone type of the hub.

        Returns:
            One of normal, restricted, priority or blocked.
        """
        return self._type

    def is_priority(self) -> bool:
        """Tell whether the hub is a priority zone.

        Returns:
            True for a priority zone.
        """
        return self.type == "priority"

    def is_restricted(self) -> bool:
        """Tell whether the hub is a restricted zone.

        Returns:
            True for a restricted zone.
        """
        return self.type == "restricted"

    def is_blocked(self) -> bool:
        """Tell whether the hub is blocked.

        Returns:
            True for a blocked zone.
        """
        return self._type == "blocked"

    def get_connection(self, hub: "Hub") -> "Connection":
        """Return the connection between this hub and another.

        Args:
            hub: The neighbouring hub.

        Returns:
            The connection.
        """
        if self._edges.get(hub) is None:
            raise ValueError(f"{hub} does not connect to {self}")
        return self._edges[hub]

    def increase_drone_count(self) -> None:
        """Count one more drone in the hub."""
        self._drones += 1

    def decrease_drone_count(self) -> None:
        """Count one less drone in the hub."""
        self._drones -= 1

    def info(self) -> list[str]:
        """Describe the hub for the hover panel.

        Returns:
            Lines of text to display.
        """
        capacity = self.capacity
        return [f"Name: {self.name}",
                f"Type: {self.type}",
                f"Coordinates: {self.coordinates}",
                ("Capacity:" +
                 f"{capacity if capacity is not None else 'Infinite'}"),
                f"Number of drones: {self._drones}"]

    def __str__(self) -> str:
        """Return the hub name.

        Returns:
            The name.
        """
        return self._name

    def __repr__(self) -> str:
        """Return the hub name.

        Returns:
            The name.
        """
        return self._name
