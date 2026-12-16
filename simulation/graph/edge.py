"""Generic graph edge."""

from .node import Node
from typing import Generic, TypeVar, Any

N = TypeVar("N", bound=Node[Any, Any])


class Edge(Generic[N]):
    """An undirected edge between two nodes."""

    def __init__(self, n1: N, n2: N):
        """Create an edge between two nodes.

        Args:
            n1: First end of the edge.
            n2: Second end of the edge.
        """
        self._n1: N = n1
        self._n2: N = n2

    def __str__(self) -> str:
        """Return the edge as 'n1-n2'.

        Returns:
            The edge name.
        """
        return f"{self._n1}-{self._n2}"

    @property
    def nodes(self) -> tuple[N, N]:
        """Return both ends of the edge.

        Returns:
            The two nodes.
        """
        return (self._n1, self._n2)

    @property
    def n1(self) -> N:
        """Return the first end of the edge.

        Returns:
            The first node.
        """
        return self._n1

    @property
    def n2(self) -> N:
        """Return the second end of the edge.

        Returns:
            The second node.
        """
        return self._n2

    def belongs(self, node: N) -> bool:
        """Tell whether a node is an end of the edge.

        Args:
            node: The node to check.

        Returns:
            True if the node is one of the ends.
        """
        return node == self._n1 or node == self._n2

    def other(self, node: N) -> N:
        """Return the opposite end of the edge.

        Args:
            node: One end of the edge.

        Returns:
            The other node.
        """
        if node == self._n1:
            return self._n2
        elif node == self._n2:
            return self._n1
        raise ValueError(f"{node} does not belong to {self}")
