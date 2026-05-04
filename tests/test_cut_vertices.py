"""Tests for the cut-vertices scaffold."""

from dapy.core import Asynchronous, Pid, Ring, System
from dapy.sim import Settings, Simulator

from cut_vertices.algorithm import CutvAlgorithm, CutvComplete, CutvState, Start, WaitPoint


def test_cut_vertices_scaffold_collects_all_processes() -> None:
    system = System(topology=Ring.of_size(5, directed=True), synchrony=Asynchronous())
    algorithm = CutvAlgorithm(system)
    settings = Settings(enable_trace=False)

    sim = Simulator.from_system(system, algorithm, settings=settings)
    sim.start()

    initiator = Pid(1)
    sim.schedule(event=Start(target=initiator))
    sim.run_to_completion()

    root_state = sim.current_configuration[initiator]
    assert isinstance(root_state, CutvState)
    assert root_state.wait_point == WaitPoint.CONFIRMING
    assert root_state.inf == set(sim.system.processes())
    assert root_state.wait_counter == 0

    complete_events = [
        timed_event.event
        for timed_event in sim.scheduled_events
        if isinstance(timed_event.event, CutvComplete)
    ]
    assert complete_events == []
