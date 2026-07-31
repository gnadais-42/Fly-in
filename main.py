import simulation
from parser import create_simulation
from display import display_simulation

def main() -> None:
    sim: simulation.Simulation = create_simulation("maps/hard/02_capacity_hell.txt")
    if sim is None:
        return
    sim.prepare_simulation()
    print(sim.get_output())
    display_simulation(sim)


if __name__ == "__main__":
    main()
