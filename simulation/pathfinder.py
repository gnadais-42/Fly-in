from __future__ import annotations
from .aliases import Location
from .connection import Connection
from .hub import Hub
from .reservation_table import ReservationTable
from .map import Map
from collections import deque
from typing import cast


class State:
    def __init__(
            self,
            previous: State | None,
            turn: int,
            location: Location,
            priority_count: int):
        self.previous: State | None = previous
        self.turn: int = turn
        self.location: Location = location
        self.priority_count = priority_count


class PathFinder:
    def __init__(self, map: Map):
        self._reservation_table = ReservationTable()
        self._map: Map = map
        self._max_turns = len(map._nodes) * 100

    @property
    def map(self) -> Map:
        return self._map

    @staticmethod
    def _choose_best_path(states: list[State]) -> State:
        best_state: State = states[0]
        for state in states:
            if state.priority_count > best_state.priority_count:
                best_state = state

        return best_state

    @staticmethod
    def _reconstruct_path(state: State) -> list[Location]:
        path: deque[Location] = deque([state.location])

        while state.previous is not None:
            state = state.previous
            path.appendleft(state.location)

        return list(path)

    @staticmethod
    def _already_visited(location: Location, state: State) -> bool:
        while state.previous is not None:
            state = state.previous
            if isinstance(state.location, Connection):
                continue
            elif location == state.location:
                return True
        return False

    @staticmethod
    def _expand(state: State) -> list[State]:
        result: list[State] = []
        location: Location = state.location

        if isinstance(location, Connection) and state.previous is not None:
            loc = cast(Hub, state.previous.location)
            result.append(State(state,
                                state.turn + 1,
                                location.other(loc),
                                state.priority_count))
            return result

        if isinstance(location, Hub):
            turn: int = state.turn + 1

            result.append(State(state,
                                turn,
                                location,
                                state.priority_count))
            for hub in location.neighbours():
                to_go: Location = hub
                prio_count: int = state.priority_count
                if hub.is_priority():
                    prio_count += 0 if PathFinder._already_visited(
                        hub, state) else 1
                elif hub.is_restricted():
                    to_go = hub.get_connection(location)
                elif hub.is_blocked():
                    continue
                result.append(State(state,
                                    turn,
                                    to_go,
                                    prio_count))
        return result

    @staticmethod
    def _better_state(s1: State, s2: State) -> State:
        if s1.priority_count > s2.priority_count:
            return s1
        else:
            return s2

    def find_path(self) -> list[Location]:
        queue: deque[State] = deque([State(None, 0, self.map.start, 0)])
        visited_locations: dict[tuple[Location, int], State] = {
            (queue[0].location, 0): queue[0]}

        possible_final_states: list[State] = []
        final_path_turn_count: int | None = None
        while (len(queue) != 0):
            current: State = queue.popleft()

            if visited_locations[(current.location,
                                  current.turn)] is not current:
                continue
            if (final_path_turn_count is not None
                    and current.turn > final_path_turn_count):
                break
            if current.turn > self._max_turns:
                break

            if current.location == self.map.end:
                possible_final_states.append(current)
                final_path_turn_count = current.turn
                continue

            states: list[State] = self._expand(current)
            for state in states:
                if (state.location, state.turn) in visited_locations:
                    if self._better_state(state, visited_locations[(
                            state.location, state.turn)]) == state:
                        visited_locations[(state.location, state.turn)] = state
                else:
                    visited_locations[(state.location, state.turn)] = state
                if self.is_available(state, state.turn):
                    queue.append(state)

        if len(possible_final_states) == 0:
            return []

        final_state: State = self._choose_best_path(possible_final_states)
        final_path: list[Location] = self._reconstruct_path(final_state)
        return final_path

    def is_available(self, state: State, turn: int) -> bool:
        location = state.location

        if not self._reservation_table.is_available(location, turn):
            return False

        if state.previous is None:
            return True

        previous = state.previous.location

        if isinstance(previous, Hub) and isinstance(location, Hub):
            if previous is location:
                return True

            connection = location.get_connection(previous)

            return self._reservation_table.is_available(connection, turn)

        return True

    def reserve_path(self, path: list[Location]) -> None:
        for turn, location in enumerate(path):
            self._reservation_table.reserve(location, turn)
            previous = path[turn - 1]
            if (turn > 0 and isinstance(location, Hub)
               and isinstance(previous, Hub)
               and path[turn - 1] is not location):
                connection = location.get_connection(previous)
                self._reservation_table.reserve(connection, turn)
