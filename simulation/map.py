from .hub import Hub
from .connection import Connection
from .graph import Graph


class Map(Graph[Hub, Connection]):
    def __init__(
            self,
            hubs: list[Hub],
            connections: list[Connection],
            start: Hub,
            end: Hub):
        super().__init__(hubs, connections)

        self._start = start
        self._end = end

    @property
    def start(self) -> Hub:
        return self._start

    @property
    def end(self) -> Hub:
        return self._end

    def get_hubs(self) -> list[Hub]:
        return [hub for hub in self._nodes.values()]

    def get_connections(self) -> list[Connection]:
        return [connection for connection in self._edges]
