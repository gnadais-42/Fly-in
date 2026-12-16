*This project has been created as part of the 42 curriculum by gnadais-.*

# Fly-in

*A pathfinding and scheduling simulator for autonomous drones.*

---

# Description

Fly-in is a Python simulation project developed as part of the 42 curriculum.

The objective of the project is to simulate multiple autonomous drones travelling through a network of interconnected hubs while respecting movement constraints such as hub capacities and connection capacities. Every drone must travel from a designated **start hub** to an **end hub** without violating the reservation rules of the network.

The project combines several computer science topics, including:

* Graph theory
* Pathfinding algorithms
* Scheduling
* Interactive visualization using Pygame

A graphical interface allows users to explore simulations, inspect hubs, navigate through maps, and watch drones move smoothly across the network.

---

# Features

* Parse map descriptions from text files.
* Validate map syntax and report parsing errors.
* Compute conflict-free paths for multiple drones.
* Interactive visualization of the simulation.
* Smooth drone movement animations.
* Camera controls (pan, zoom and automatic map fitting).
* Hover tooltips displaying hub information.
* Menu system for selecting maps.
* Automatic loading of available simulations.

---

# Instructions

## Requirements

* Python 3.10 (or newer)
* pygame-ce

Install the dependencies with

```bash
make install
```

or

```bash
make run
```

(Automatically installs if venv is not already present).

## Running the program

```bash
make run
```

The main menu allows the user to browse the available maps and launch any simulation.

To run a specific map file directly:

```bash
python3 main.py path/to/map.txt
```

This prints the turn-by-turn output and the total number of turns to the
terminal, then opens the viewer on that map. Parsing errors are reported with
the line number and cause, and maps where no path connects the start hub to
the end hub are reported as unsolvable.

---

# Controls

## Menu

* **Select Map** — open the map browser.
* **Exit** — close the application.

## Simulation

| Key               | Action                   |
| ----------------- | ------------------------ |
| Left Mouse Drag   | Pan camera               |
| Mouse Wheel       | Zoom                     |
| →                 | Advance one turn         |
| ←                 | Go back one turn         |
| Space             | Play / Pause simulation  |
| C                 | Center camera on the map |
| R                 | Reset simulation         |
| ESC / Menu Button | Open pause menu          |

Hovering the mouse over a hub displays additional information.

---

# Input Format

Maps are described using a simple text format.

Example:

```text
nb_drones: 3

start_hub: A 0 0
hub: B 5 2 [zone=priority color=yellow]
hub: C 10 0 [zone=restricted max_drones=2]
end_hub: D 15 0

connection: A-B
connection: B-C
connection: C-D
```

Supported hub modifiers include:

* zone

  * normal
  * priority
  * restricted
  * blocked
* color
* max_drones

Supported connection modifiers include:

* max_link_capacity

---

# Example Output

For the example above, a possible output could be

```text
D1-B
D1-B-C D2-B
D1-C D2-B-C D3-B
D1-D D2-C D3-B-C
D2-D D3-C
D3-D
...
```

Each line represents one simulation turn.

Every movement is only printed when a drone actually changes location.

---

# Algorithm and Implementation Strategy

The project models the Map as an undirected graph.

## Parser

The parser validates the input file before constructing the simulation. It verifies:

* valid syntax
* duplicate definitions
* invalid modifiers
* invalid colours
* undefined hubs
* malformed coordinates

Only after successful validation is the simulation constructed.

---

## Pathfinding

Each drone computes its route independently using a breadth-first search (BFS).

Unlike a traditional shortest-path BFS, the search also considers the temporal dimension.

A state consists of:

* current location
* current turn
* previous state
* accumulated priority score

The reservation table keeps track of occupied hubs and connections at every simulation turn. Whenever a movement would violate a capacity constraint, the algorithm inserts waiting states until the move becomes possible.

Among paths requiring the same number of turns, preference is given to those that pass through the greatest number of priority hubs.

---

## Reservation System

After a path is found, every visited hub and traversed connection is reserved for the corresponding turns.

Subsequent drones therefore compute paths while considering previously reserved resources, guaranteeing that the final simulation contains no conflicts.

---

## Simulation

The simulation stores every drone's complete route before execution.

During playback, advancing one turn simply updates each drone's position according to its precomputed path.

This approach allows:

* instant stepping forwards and backwards
* replaying simulations
* smooth animation between turns

---

# Visual Representation

The project includes an interactive visualization built with Pygame.

Features include:

* automatic camera centering
* automatic zoom-to-fit
* smooth drone interpolation between turns
* easing animation to simulate drones slowing down before reaching their destinations
* animated drone sprites
* coloured hubs representing different zone types
* hover information panels
* map browser
* pause menu with translucent overlay

These features make it significantly easier to understand both the computed routes and the scheduling decisions made by the algorithm.

---

# Technical Choices

Several implementation decisions were made to improve maintainability and responsiveness:

* Separation between parsing, simulation, visualization and application logic.
* Object-oriented design for hubs, connections, drones and maps.
* Precomputed paths rather than computing routes during playback.
* Camera abstraction allowing world coordinates to remain independent from screen coordinates.
* State-based application architecture separating menus from the simulation.

---

# Resources

## Documentation

* Python Documentation — https://docs.python.org/3/
* Pygame Documentation — https://www.pygame.org/docs/
* Python pathlib — https://docs.python.org/3/library/pathlib.html

## References

* Breadth-First Search (BFS)
* Graph Theory
* Reservation-based Pathfinding

## AI Usage

ChatGPT (OpenAI) was used throughout development as an assistant for:

* discussing software architecture;
* debugging Python code;
* refining animation techniques;
* writing this README lol

All design decisions, implementation, testing, and final code were written and validated by the project author.

---
