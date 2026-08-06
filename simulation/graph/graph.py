from .node import Node
from .edge import Edge
from collections.abc import Sequence
from typing import Generic, TypeVar, Any

N = TypeVar("N", bound=Node[Any, Any])
E = TypeVar("E", bound=Edge[Any])


class Graph(Generic[N, E]):
    def __init__(self, nodes: Sequence[N], edges: Sequence[E]):
        self._nodes: dict[str, N] = {}
        self._edges: list[E] = []

        for node in nodes:
            self.add_node(node)

        for edge in edges:
            self.add_edge(edge)

    def add_node(self, node: N) -> None:
        self._nodes[node.id] = node

    def add_edge(self, edge: E) -> None:
        node1, node2 = edge.nodes
        if node1.id not in self._nodes:
            raise ValueError(f"Node {node1} not present in graph")
        if node2.id not in self._nodes:
            raise ValueError(f"Node {node2} not present in graph")
        node1.add_edge(edge)
        node2.add_edge(edge)
        self._edges.append(edge)
