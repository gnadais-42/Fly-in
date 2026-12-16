"""Reservation table used to avoid conflicts between drones."""

from .aliases import Location


class ReservationTable:
    """Track how many drones use each location at each turn."""

    def __init__(self) -> None:
        """Create an empty reservation table."""
        self._table: dict[int, dict[Location, int]] = {}
        self._last_turn: int = 0

    @property
    def last_turn(self) -> int:
        """Return the latest turn that holds a reservation."""
        return self._last_turn

    def is_available(self, location: Location, turn: int) -> bool:
        """Tell whether a location has room at a turn.

        Args:
            location: The hub or connection to check.
            turn: The simulation turn.

        Returns:
            True if one more drone fits.
        """
        turn_reservations: dict[Location, int] | None = self._table.get(turn)
        if turn_reservations is None:
            return True

        drones_in_location: int | None = turn_reservations.get(location)
        if drones_in_location is None:
            return True

        if location.capacity is None:
            return True

        return drones_in_location < location.capacity

    def reserve(self, location: Location, turn: int) -> None:
        """Reserve a place in a location at a turn.

        Args:
            location: The hub or connection to check.
            turn: The simulation turn.
        """
        self._last_turn = max(self._last_turn, turn)
        turn_reservations: dict[Location, int] | None = self._table.get(turn)
        if turn_reservations is None:
            self._table[turn] = {location: 1}
            return

        if turn_reservations.get(location) is None:
            turn_reservations[location] = 1
            return

        turn_reservations[location] += 1
