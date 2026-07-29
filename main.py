import simulation
from parser import create_simulation
from display import display_simulation

def main() -> None:
    sim: simulation.Simulation = create_simulation("maps/medium/02_circular_loop.txt")
    if sim is None:
        return
    sim.prepare_simulation()
    display_simulation(sim)


if __name__ == "__main__":
    main()
