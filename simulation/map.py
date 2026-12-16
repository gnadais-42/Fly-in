"""Map graph with its start and end hubs."""

from .hub import Hub
from .connection import Connection
from .graph import Graph
from collections import deque


class Map(Graph[Hub, Connection]):
    """The graph of hubs and connections, with its start and end."""

    def __init__(
            self,
            hubs: list[Hub],
            connections: list[Connection],
            start: Hub,
            end: Hub):
        """Build the map graph.

        Args:
            hubs: Every hub of the map.
            connections: Every connection of the map.
            start: The start hub.
            end: The end hub.
        """
        super().__init__(hubs, connections)

        self._start = start
        self._end = end

    @property
    def start(self) -> Hub:
        """Return the start hub.

        Returns:
            The start hub.
        """
        return self._start

    @property
    def end(self) -> Hub:
        """Return the end hub.

        Returns:
            The end hub.
        """
        return self._end

    def get_hubs(self) -> list[Hub]:
        """Return every hub of the map.

        Returns:
            The hubs.
        """
        return [hub for hub in self._nodes.values()]

    def get_connections(self) -> list[Connection]:
        """Return every connection of the map.

        Returns:
            The connections.
        """
        return [connection for connection in self._edges]

    def is_solvable(self) -> bool:
        """Tell whether the end hub can be reached from the start hub.

        Blocked hubs can't be entered, so they are skipped.

        Returns:
            True if a path from start to end exists.
        """
        if self._end.is_blocked():
            return False
        seen: set[Hub] = {self._start}
        queue: deque[Hub] = deque([self._start])
        while queue:
            hub = queue.popleft()
            if hub is self._end:
                return True
            for neighbour in hub.neighbours():
                if neighbour not in seen and not neighbour.is_blocked():
                    seen.add(neighbour)
                    queue.append(neighbour)
        return False
