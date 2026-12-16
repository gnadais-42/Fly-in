"""Connection between two hubs."""

from .hub import Hub
from .graph import Edge


class Connection(Edge[Hub]):
    """A bidirectional link between two hubs."""

    def __init__(self, hub1: Hub, hub2: Hub, capacity: int):
        """Create a connection between two hubs.

        Args:
            hub1: First hub of the connection.
            hub2: Second hub of the connection.
            capacity: How many drones the connection holds at once.
        """
        super().__init__(hub1, hub2)

        self._name = f"{hub1}-{hub2}"
        self._capacity = capacity
        self._drones: int = 0
        self._coordinates: tuple[float, float] = self._get_coordinates()

    def _get_coordinates(self) -> tuple[float, float]:
        """Compute the midpoint of the connection.

        Returns:
            The midpoint, used to draw drones in flight.
        """
        x1, y1 = self.n1.coordinates
        x2, y2 = self.n2.coordinates

        return ((x1 + x2) / 2, (y1 + y2) / 2)

    @property
    def coordinates(self) -> tuple[float, float]:
        """Return the midpoint of the connection.

        Returns:
            The midpoint coordinates.
        """
        return self._coordinates

    @property
    def capacity(self) -> int:
        """Return how many drones may use the connection at once.

        Returns:
            The link capacity.
        """
        return self._capacity

    def __str__(self) -> str:
        """Return the connection name, 'hub1-hub2'.

        Returns:
            The connection name.
        """
        return f"{self.n1}-{self.n2}"

    def increase_drone_count(self) -> None:
        """Count one more drone on the connection."""
        self._drones += 1

    def decrease_drone_count(self) -> None:
        """Count one less drone on the connection."""
        self._drones -= 1

    def __repr__(self) -> str:
        """Return the connection name.

        Returns:
            The connection name.
        """
        return self._name

    def info(self) -> list[str]:
        """Describe the connection for the hover panel.

        Returns:
            Lines of text to display.
        """
        return [f"Name: {self._name}",
                f"Capacity: {self.capacity}",
                f"Number of drones: {self._drones}"]
