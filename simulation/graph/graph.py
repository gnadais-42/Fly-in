from .node import Node
from .edge import Edge

class Graph:
    def __init__(self, nodes: list[Node], edges: list[Edge]):
        self._nodes: dict[str, Node] = {}
        self._edges: list[Edge] = []

        for node in nodes:
            self.add_node(node)

        for edge in edges:
            self.add_edge(edge)

    def add_node(self, node: Node) -> None:
        self._nodes[node.id] = node

    def add_edge(self, edge: Edge) -> None:
        node1, node2 = edge.nodes
        if node1.id not in self._nodes:
            raise ValueError(f"Node {node1} not present in graph")
        if node2.id not in self._nodes:
            raise ValueError(f"Node {node2} not present in graph")
        node1.add_edge(edge)
        node2.add_edge(edge)
        self._edges.append(edge)
