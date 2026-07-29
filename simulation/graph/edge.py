from .node import Node

class Edge:
    def __init__(self, n1: Node, n2: Node):
        self._node1: Node = n1
        self._node2: Node = n2

    def __str__(self) -> str:
        return f"{self._node1}-{self._node2}"
    
    @property
    def nodes(self) -> tuple[Node, Node]:
        return (self._node1, self._node2)
    
    def belongs(self, node: Node) -> bool:
        return node == self._node1 or node == self._node2
    
    def other(self, node: Node) -> Node:
        if node == self._node1:
            return self._node2
        elif node == self._node2:
            return self._node1
        raise ValueError(f"{node} does not belong to {self}")
    