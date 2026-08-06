from .node import Node
from typing import Generic, TypeVar, Any

N = TypeVar("N", bound=Node[Any, Any])


class Edge(Generic[N]):
    def __init__(self, n1: N, n2: N):
        self._n1: N = n1
        self._n2: N = n2

    def __str__(self) -> str:
        return f"{self._n1}-{self._n2}"

    @property
    def nodes(self) -> tuple[N, N]:
        return (self._n1, self._n2)

    @property
    def n1(self) -> N:
        return self._n1

    @property
    def n2(self) -> N:
        return self._n2

    def belongs(self, node: N) -> bool:
        return node == self._n1 or node == self._n2

    def other(self, node: N) -> N:
        if node == self._n1:
            return self._n2
        elif node == self._n2:
            return self._n1
        raise ValueError(f"{node} does not belong to {self}")
