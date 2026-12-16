"""Drone model."""

from __future__ import annotations
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from .aliases import Location
    from .hub import Hub


class Drone:
    """A drone moving through the map."""

    def __init__(self, start: Hub, id: str):
        """Create a drone at the start hub.

        Args:
            start: The start hub.
            id: Drone identifier, such as 'D1'.
        """
        self._location: Location = start
        self._id = id

    def __str__(self) -> str:
        """Return the drone identifier.

        Returns:
            The identifier.
        """
        return self._id

    @property
    def id(self) -> str:
        """Return the drone identifier.

        Returns:
            The identifier.
        """
        return self._id

    @property
    def location(self) -> Location:
        """Return the hub or connection the drone is on.

        Returns:
            The current location.
        """
        return self._location

    def move_to(self, destination: Location) -> None:
        """Move the drone and update drone counts.

        Args:
            destination: Where the drone moves to.
        """
        self._location.decrease_drone_count()
        destination.increase_drone_count()
        self._location = destination
