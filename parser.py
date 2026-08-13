import pygame
from simulation import Simulation
from simulation.hub import Hub
from simulation.connection import Connection
from pathlib import Path
from typing import Any


class ParsingError(Exception):
    pass


class Parser:
    def __init__(self) -> None:
        self.nb_drones: int = 0
        self.start: str = ""
        self.end: str = ""
        self.zones: dict[str, dict[str, Any]] = {}
        self.connections: dict[str, list[tuple[str, int]]] = {}
        self.valid: bool = False

    @staticmethod
    def is_empty(line: str) -> bool:
        return line.strip() == ""

    @staticmethod
    def is_color(color: str) -> bool:
        if color == "rainbow":
            return True
        try:
            pygame.Color(color)
            return True
        except ValueError:
            return False

    def parse_file(self, filename: str | Path) -> int:
        try:
            with open(filename) as f:
                n_line: int = 1
                first_line: str = f.readline()
                while (first_line.startswith("#") or self.is_empty(
                        first_line)) and not first_line == "":
                    first_line = f.readline()
                self.parse_first_line(first_line)
                n_line += 1
                for line in f:
                    if line.startswith("#"):
                        n_line += 1
                        continue
                    elif self.is_empty(line):
                        n_line += 1
                        continue
                    elif line.startswith("hub:"):
                        self.parse_hub(line, "hub")
                    elif line.startswith("connection:"):
                        self.parse_connection(line)
                    elif line.startswith("start_hub:"):
                        if self.start != "":
                            raise ParsingError(
                                "Start hub can't be defined more than once")
                        self.start = self.parse_hub(line, "start_hub")
                    elif line.startswith("end_hub:"):
                        if self.end != "":
                            raise ParsingError(
                                "End hub can't be defined more than once")
                        self.end = self.parse_hub(line, "end_hub")
                    else:
                        raise ParsingError("Unknown beginning of line")
                    n_line += 1
            if self.start == "":
                raise ParsingError("No start_hub defined")

            if self.end == "":
                raise ParsingError("No end_hub defined")
        except (FileNotFoundError, PermissionError) as e:
            print(e)
            return 1
        except ParsingError as e:
            self.valid = False
            print(f"Parsing Error on file {filename} on line {n_line}:", e)
            return 1
        self.valid = True
        return 0

    def parse_first_line(self, line: str) -> None:
        if ":" not in line:
            raise ParsingError("First line must be 'nb_drones: <number>'")
        prefix, value = line.split(":", 1)
        if prefix.strip() != "nb_drones":
            raise ParsingError("First line must be of format "
                               "'nb_drones: <number of drones>'")
        try:
            self.nb_drones = int(value.strip())
        except ValueError:
            raise ParsingError("First line must be of format "
                               "'nb_drones: <number of drones>'")
        if self.nb_drones < 1:
            raise ParsingError("Number of drones must be a positive integer")

    def parse_hub(self, line: str, prefix: str) -> str:
        line = line.strip()
        attributes: list[str] = [s for s in line.split(" ") if s != ""]
        if len(attributes) < 4:
            raise ParsingError(f"{prefix} lines must be in format '{prefix}: "
                               "<name> <x coordinate>"
                               " <y coordinate> <[modifiers], optional>'")
        if "-" in attributes[1]:
            raise ParsingError("Hub names can't have the character '-'")
        if len(attributes) > 4:
            if not attributes[4].startswith(
                    "[") or not attributes[-1].endswith("]"):
                raise ParsingError(f"Hub lines must be in format '{prefix}: "
                                   "<name> <x coordinate>"
                                   " <y coordinate> <[modifiers], optional>'")
            attributes[4] = attributes[4].removeprefix("[")
            attributes[-1] = attributes[-1].removesuffix("]")
        try:
            coordinates = (int(attributes[2]), int(attributes[3]))
            if attributes[1] in self.zones:
                raise ParsingError(
                    f"Hub '{attributes[1]}' can't be defined more than once")
            self.zones[attributes[1]] = {"coordinates": coordinates}
        except ValueError:
            raise ParsingError("Coordinates must be valid integers")
        modifiers = attributes[4::]
        self.parse_hub_mods(modifiers, self.zones[attributes[1]])
        if prefix == "start_hub" or prefix == "end_hub":
            self.zones[attributes[1]]["max_drones"] = None
        return (attributes[1])

    @staticmethod
    def parse_hub_mods(modifiers: list[str], hub: dict[str, Any]) -> None:
        for mod in modifiers:
            k_v: list[str] = mod.split("=")
            if len(k_v) != 2:
                raise ParsingError(
                    "Hub modifiers must be in format <type=mod>")
            if hub.get(k_v[0], None) is not None:
                raise ParsingError(f"Multiple definition of {k_v[0]} modifier")
            if k_v[0] == "zone":
                if k_v[1] not in ("normal", "restricted",
                                  "priority", "blocked"):
                    raise ParsingError(f"Invalid zone '{k_v[1]}'")
                hub["zone"] = k_v[1]
            elif k_v[0] == "color":
                if not Parser.is_color(k_v[1]):
                    raise ParsingError(f"'{k_v[1]}' is not a valid color")
                hub["color"] = k_v[1]
            elif k_v[0] == "max_drones":
                try:
                    n = int(k_v[1])
                    if n <= 0:
                        raise ParsingError(
                            "max_drones must be a positive integer")
                except ValueError:
                    raise ParsingError(
                        f"'{k_v[1]}' is not a valid integer for max_drones")
                hub["max_drones"] = n
            else:
                raise ParsingError(f"Invalid modifier '{k_v[0]}'")
        if hub.get("zone", None) is None:
            hub["zone"] = "normal"
        if hub.get("color", None) is None:
            hub["color"] = "gray"
        if hub.get("max_drones", None) is None:
            hub["max_drones"] = 1

    def parse_connection(self, line: str) -> None:
        line = line.strip()
        attributes: list[str] = [s for s in line.split(" ") if s != ""]
        if len(attributes) < 2 or len(attributes) > 3:
            raise ParsingError(
                "Connection lines should be in format 'connection: "
                "<hub-hub> <[modifiers], optional>'")
        zones: list[str] = attributes[1].split("-")
        if len(zones) != 2:
            raise ParsingError("Connection lines should be "
                               "in format 'connection: "
                               "<hub-hub> <[modifiers], optional>'")
        zone1 = zones[0]
        zone2 = zones[1]
        max_link = 1
        if zone1 not in self.zones:
            raise ParsingError(f"Hub '{zone1}' is not defined")
        if zone2 not in self.zones:
            raise ParsingError(f"Hub '{zone2}' is not defined")
        if self.connections.get(zone1) is None:
            self.connections[zone1] = []
        if self.connections.get(zone2) is None:
            self.connections[zone2] = []
        for connection in self.connections[zone1]:
            if connection[0] == zone2:
                raise ParsingError(
                    f"Connection '{attributes[1]}' is already established")
        if len(attributes) == 3:
            if (not attributes[2].startswith("[")
                    or not attributes[2].endswith("]")):
                raise ParsingError("Connection lines must be in format"
                                   "'hub: <name> <x coordinate>"
                                   " <y coordinate> <[modifiers], optional>'")
            attributes[2] = attributes[2].removeprefix("[")
            attributes[2] = attributes[2].removesuffix("]")
            mods = attributes[2].split("=")
            if len(mods) != 2:
                raise ParsingError(
                    "Connection modifiers must be in format <type=mod>")
            if mods[0] != "max_link_capacity":
                raise ParsingError(f"Invalid modification '{mods[0]}'")
            try:
                max_link = int(mods[1])
                if max_link <= 0:
                    raise ParsingError(
                        "Max link capacity should be a positive integer")
            except ValueError:
                raise ParsingError(f"'{mods[1]}' is not a valid integer")
        self.connections[zone1].append((zone2, max_link))
        self.connections[zone2].append((zone1, max_link))

    def get_simulation(self) -> Simulation | None:
        if not self.valid:
            return None

        hubs: list[Hub] = []
        dict_hubs: dict[str, Hub] = {}
        connections: list[Connection] = []
        for name, attributes in self.zones.items():
            hub = Hub(name, attributes)
            hubs.append(hub)
            dict_hubs[name] = hub

        for source_name, target_list in self.connections.items():
            for target_name, capacity in target_list:
                if target_name < source_name:
                    connections.append(Connection(dict_hubs[source_name],
                                                  dict_hubs[target_name],
                                                  capacity))

        start_hub: Hub = dict_hubs[self.start]
        end_hub: Hub = dict_hubs[self.end]

        sim = Simulation(self.nb_drones,
                         hubs,
                         connections,
                         start_hub,
                         end_hub)

        return sim


def create_simulation(filename: str) -> Simulation | None:
    parser = Parser()
    if parser.parse_file(filename) != 0:
        return None

    hubs: list[Hub] = []
    dict_hubs: dict[str, Hub] = {}
    connections: list[Connection] = []
    for name, attributes in parser.zones.items():
        hub = Hub(name, attributes)
        hubs.append(hub)
        dict_hubs[name] = hub

    for source_name, target_list in parser.connections.items():
        for target_name, capacity in target_list:
            connections.append(Connection(dict_hubs[source_name],
                                          dict_hubs[target_name],
                                          capacity))

    start_hub: Hub = dict_hubs[parser.start]
    end_hub: Hub = dict_hubs[parser.end]

    sim = Simulation(parser.nb_drones,
                     hubs,
                     connections,
                     start_hub,
                     end_hub)

    return sim
