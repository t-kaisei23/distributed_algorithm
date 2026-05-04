"""
Simulation runner for your algorithm.

Run with: uv run run-my-algo
Or: uv run python -m my_algo.run_my_algo
"""
from pathlib import Path
from dapy.core import Asynchronous, Ring, System, Pid
from dapy.sim import Settings, Simulator
from .algorithm import PIFAlgorithm, Start, PIFComplete


def main() -> None:
    system = System(
        topology=Ring.of_size(5),
        synchrony=Asynchronous(),
    )

    print("=" * 60)
    print("Distributed Algorithm Simulation")
    print("=" * 60)
    print(f"Topology: {type(system.topology).__name__} with {len(list(system.processes()))} processes")
    print(f"Synchrony: {type(system.synchrony).__name__}")
    print()


    # Sample code to run your algorithm once implemented
    algorithm = PIFAlgorithm(system)
    settings = Settings(enable_trace=True)
    sim = Simulator.from_system(system, algorithm, settings=settings)
    sim.start()
    sim.schedule(event=Start(target=Pid(1)))
    sim.run_to_completion()
    traces_dir = Path("traces")
    traces_dir.mkdir(exist_ok=True)
    trace_file = traces_dir / "pif_trace.pkl"

    with open(trace_file, "wb") as f:
        assert sim.trace is not None
        f.write(sim.trace.dump_pickle())

    return


if __name__ == "__main__":
    main()
