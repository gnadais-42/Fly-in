"""Parser for Fly-in map files.

Reads a map description, validates it line by line and builds a
:class:`Simulation` from it.
"""

from simulation import Simulation
from simulation.hub import Hub
from simulation.connection import Connection
from pathlib import Path
from typing import Any


ZONE_TYPES: tuple[str, ...] = ("normal", "restricted", "priority", "blocked")
HUB_PREFIXES: tuple[str, ...] = ("start_hub", "end_hub", "hub")


class ParsingError(Exception):
    """Raised when a map file does not follow the expected format."""


class Parser:
    """Parse and validate a map file.

    Attributes:
        nb_drones: Number of drones declared on the first line.
        start: Name of the start hub.
        end: Name of the end hub.
        zones: Hub attributes, keyed by hub name.
        connections: For each hub, the hubs it links to and the link
            capacity.
        valid: Whether the last parsed file was valid.
    """

    def __init__(self) -> None:
        """Create an empty parser."""
        self.nb_drones: int = 0
        self.start: str = ""
        self.end: str = ""
        self.zones: dict[str, dict[str, Any]] = {}
        self.connections: dict[str, list[tuple[str, int]]] = {}
        self.valid: bool = False

    @staticmethod
    def strip_comment(line: str) -> str:
        """Remove a '#' comment and surrounding whitespace from a line.

        Args:
            line: Raw line from the file.

        Returns:
            The line without its comment, stripped.
        """
        return line.split("#", 1)[0].strip()

    @staticmethod
    def is_color(color: str) -> bool:
        """Tell whether a color value is acceptable.

        Any single-word string is a valid color.

        Args:
            color: The color value from the metadata block.

        Returns:
            True if the value is a non-empty single word.
        """
        return color != "" and len(color.split()) == 1

    @staticmethod
    def split_metadata(text: str) -> tuple[list[str], list[str]]:
        """Split a line body into its words and its metadata tags.

        The metadata block is the part between '[' and ']' at the end of
        the line. Spaces inside the brackets are allowed.

        Args:
            text: The line after its 'prefix:' part.

        Returns:
            A tuple (words before the block, tags inside the block).

        Raises:
            ParsingError: If the brackets are malformed.
        """
        if "[" not in text and "]" not in text:
            return text.split(), []
        start = text.find("[")
        end = text.find("]")
        if (start == -1 or end == -1 or end < start
                or text.count("[") != 1 or text.count("]") != 1
                or text[end + 1:].strip() != ""):
            raise ParsingError(
                "Metadata must be a single block '[...]' at the end of "
                "the line")
        return text[:start].split(), text[start + 1:end].split()

    @staticmethod
    def split_tag(tag: str) -> tuple[str, str]:
        """Split a 'key=value' metadata tag.

        Args:
            tag: The tag text.

        Returns:
            The key and the value.

        Raises:
            ParsingError: If the tag is not in 'key=value' form.
        """
        key, sep, value = tag.partition("=")
        if sep == "" or key == "" or value == "" or "=" in value:
            raise ParsingError(
                f"Invalid metadata '{tag}': must be in format <key=value>")
        return key, value

    @staticmethod
    def positive_int(value: str, name: str) -> int:
        """Convert a metadata value to a positive integer.

        Args:
            value: The text to convert.
            name: The metadata key, used in the error message.

        Returns:
            The integer value.

        Raises:
            ParsingError: If the value is not a positive integer.
        """
        try:
            number = int(value)
        except ValueError:
            raise ParsingError(f"'{value}' is not a valid integer for {name}")
        if number <= 0:
            raise ParsingError(f"{name} must be a positive integer")
        return number

    def parse_file(self, filename: str | Path) -> int:
        """Parse a map file and store its content.

        Errors are printed with the line number and cause.

        Args:
            filename: Path of the map file.

        Returns:
            0 if the file is valid, 1 otherwise.
        """
        self.valid = False
        n_line: int = 0
        try:
            with open(filename, encoding="utf-8") as f:
                first_line_seen = False
                for n_line, raw_line in enumerate(f, start=1):
                    line = self.strip_comment(raw_line)
                    if line == "":
                        continue
                    if not first_line_seen:
                        self.parse_first_line(line)
                        first_line_seen = True
                    else:
                        self.parse_line(line)
            if not first_line_seen:
                raise ParsingError("First line must be 'nb_drones: <number>'")
            if self.start == "":
                raise ParsingError("No start_hub defined")
            if self.end == "":
                raise ParsingError("No end_hub defined")
        except (OSError, UnicodeDecodeError) as e:
            print(f"Could not read {filename}: {e}")
            return 1
        except ParsingError as e:
            where = f"line {n_line}" if n_line > 0 else "end of file"
            print(f"Parsing Error on file {filename} on {where}: {e}")
            return 1
        self.valid = True
        return 0

    def parse_line(self, line: str) -> None:
        """Dispatch a non-empty line to the matching parser.

        Args:
            line: Line without comment or surrounding whitespace.

        Raises:
            ParsingError: If the line prefix is unknown or invalid.
        """
        prefix, sep, body = line.partition(":")
        prefix = prefix.strip()
        if sep == "":
            raise ParsingError(f"Unknown line '{line}'")
        if prefix == "connection":
            self.parse_connection(body)
        elif prefix in HUB_PREFIXES:
            if prefix == "start_hub" and self.start != "":
                raise ParsingError(
                    "Start hub can't be defined more than once")
            if prefix == "end_hub" and self.end != "":
                raise ParsingError(
                    "End hub can't be defined more than once")
            name = self.parse_hub(body, prefix)
            if prefix == "start_hub":
                self.start = name
            elif prefix == "end_hub":
                self.end = name
        elif prefix == "nb_drones":
            raise ParsingError("nb_drones must be defined only on the "
                               "first line")
        else:
            raise ParsingError(f"Unknown line type '{prefix}'")

    def parse_first_line(self, line: str) -> None:
        """Parse the 'nb_drones: <number>' line.

        Args:
            line: The first meaningful line of the file.

        Raises:
            ParsingError: If the line is not a valid drone count.
        """
        prefix, sep, value = line.partition(":")
        if sep == "" or prefix.strip() != "nb_drones":
            raise ParsingError("First line must be of format "
                               "'nb_drones: <number of drones>'")
        try:
            self.nb_drones = int(value.strip())
        except ValueError:
            raise ParsingError("First line must be of format "
                               "'nb_drones: <number of drones>'")
        if self.nb_drones < 1:
            raise ParsingError("Number of drones must be a positive integer")

    def parse_hub(self, body: str, prefix: str) -> str:
        """Parse a hub definition and store it.

        Args:
            body: The line after 'prefix:'.
            prefix: One of 'hub', 'start_hub' or 'end_hub'.

        Returns:
            The name of the hub.

        Raises:
            ParsingError: If the hub definition is invalid.
        """
        words, tags = self.split_metadata(body)
        if len(words) != 3:
            raise ParsingError(f"{prefix} lines must be in format '{prefix}: "
                               "<name> <x> <y> [metadata]'")
        name, x, y = words
        if "-" in name:
            raise ParsingError("Hub names can't contain the character '-'")
        if name in self.zones:
            raise ParsingError(f"Hub '{name}' can't be defined more than once")
        try:
            coordinates = (int(x), int(y))
        except ValueError:
            raise ParsingError("Coordinates must be valid integers")
        hub: dict[str, Any] = {"coordinates": coordinates}
        self.parse_hub_mods(tags, hub, prefix in ("start_hub", "end_hub"))
        self.zones[name] = hub
        return name

    @staticmethod
    def parse_hub_mods(modifiers: list[str], hub: dict[str, Any],
                       unlimited: bool = False) -> None:
        """Parse hub metadata tags into the hub dictionary.

        Args:
            modifiers: The 'key=value' tags.
            hub: The hub attributes to fill in.
            unlimited: True for start and end hubs, whose max_drones is
                ignored.

        Raises:
            ParsingError: If a tag is invalid or repeated.
        """
        seen: set[str] = set()
        for mod in modifiers:
            key, value = Parser.split_tag(mod)
            if key in seen:
                raise ParsingError(f"Multiple definition of {key} modifier")
            seen.add(key)
            if key == "zone":
                if value not in ZONE_TYPES:
                    raise ParsingError(f"Invalid zone '{value}'")
                hub["zone"] = value
            elif key == "color":
                if not Parser.is_color(value):
                    raise ParsingError(f"'{value}' is not a valid color")
                hub["color"] = value
            elif key == "max_drones":
                if not unlimited:
                    hub["max_drones"] = Parser.positive_int(value,
                                                            "max_drones")
            else:
                raise ParsingError(f"Invalid modifier '{key}'")
        hub.setdefault("zone", "normal")
        hub.setdefault("color", "gray")
        hub.setdefault("max_drones", 1)
        if unlimited:
            hub["max_drones"] = None

    def parse_connection(self, body: str) -> None:
        """Parse a connection definition and store it.

        Args:
            body: The line after 'connection:'.

        Raises:
            ParsingError: If the connection is invalid or duplicated.
        """
        words, tags = self.split_metadata(body)
        if len(words) != 1:
            raise ParsingError("Connection lines must be in format "
                               "'connection: <hub1>-<hub2> [metadata]'")
        zones: list[str] = words[0].split("-")
        if len(zones) != 2 or "" in zones:
            raise ParsingError("Connection lines must be in format "
                               "'connection: <hub1>-<hub2> [metadata]'")
        zone1, zone2 = zones
        for zone in zones:
            if zone not in self.zones:
                raise ParsingError(f"Hub '{zone}' is not defined")
        if zone1 == zone2:
            raise ParsingError(f"Hub '{zone1}' can't connect to itself")
        for target, _ in self.connections.get(zone1, []):
            if target == zone2:
                raise ParsingError(
                    f"Connection '{words[0]}' is already established")
        max_link = 1
        seen: set[str] = set()
        for tag in tags:
            key, value = self.split_tag(tag)
            if key in seen:
                raise ParsingError(f"Multiple definition of {key} modifier")
            seen.add(key)
            if key != "max_link_capacity":
                raise ParsingError(f"Invalid connection modifier '{key}'")
            max_link = self.positive_int(value, "max_link_capacity")
        self.connections.setdefault(zone1, []).append((zone2, max_link))
        self.connections.setdefault(zone2, []).append((zone1, max_link))

    def get_simulation(self) -> Simulation | None:
        """Build a simulation from the parsed map.

        Returns:
            The simulation, or None if the last parsed file was invalid.
        """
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

        return Simulation(self.nb_drones,
                          hubs,
                          connections,
                          dict_hubs[self.start],
                          dict_hubs[self.end])
