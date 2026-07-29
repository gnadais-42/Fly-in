from .aliases import Location

class ReservationTable:
    def __init__(self):
        self._table: dict[int, dict[Location, int]] = {}
    
    def is_available(self, location: Location, turn: int) -> bool:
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
        turn_reservations: dict[Location, int] | None = self._table.get(turn)
        if turn_reservations is None:
            self._table[turn] = {location: 1}
            return

        if turn_reservations.get(location) is None:
            turn_reservations[location] = 1
            return
        
        turn_reservations[location] += 1
