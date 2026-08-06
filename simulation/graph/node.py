from __future__ import annotations
from typing import TYPE_CHECKING
from typing import Generic, TypeVar, Any

N = TypeVar("N", bound="Node[Any, Any]")
E = TypeVar("E", bound="Edge[Any]")

if TYPE_CHECKING:
    from .edge import Edge


class Node(Generic[N, E]):
    count: int = 0

    def __init__(self) -> None:
        Node.count += 1
        self._id: str = f"N-{Node.count}"
        self._edges: dict[N, E] = {}

    def add_edge(self, edge: E) -> None:
        if not edge.belongs(self):
            raise ValueError(f"Node {self} does not belong to edge {edge}")

        self._edges[edge.other(self)] = edge

    def neighbours(self) -> list[N]:
        return [n for n in self._edges]

    @property
    def id(self) -> str:
        return self._id

    def __str__(self) -> str:
        return f"Node-{self.id}"

    def __repr__(self) -> str:
        return f"Node-{self.id}"
