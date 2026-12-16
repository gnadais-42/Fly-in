"""Type aliases shared by the simulation package."""

from __future__ import annotations
from typing import TypeAlias

from .hub import Hub
from .connection import Connection

Location: TypeAlias = Hub | Connection
