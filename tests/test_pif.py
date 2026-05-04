"""Tests for the PIF algorithm."""

from dapy.core import Asynchronous, Pid, Ring, System
from dapy.sim import Settings, Simulator

from pif.algorithm import PIFAlgorithm, PIFState, Start


def test_pif_reaches_all_processes_and_builds_a_tree() -> None:
    system = System(topology=Ring.of_size(5), synchrony=Asynchronous())
    algorithm = PIFAlgorithm(system)
    settings = Settings(enable_trace=False)

    sim = Simulator.from_system(system, algorithm, settings=settings)
    sim.start()

    initiator = Pid(1)
    sim.schedule(event=Start(target=initiator))
    sim.run_to_completion()

    root_children = set()
    root_collected_values = set()

    for pid in sim.system.processes():
        state = sim.current_configuration[pid]
        assert isinstance(state, PIFState)

        if pid == initiator:
            assert state.context.parent == initiator
            root_children = state.context.children
            root_collected_values = state.context.collected_values
        else:
            assert state.context.parent is not None

        assert state.context.expected_messages == 0

    assert root_children
    assert len(root_collected_values) == 5
    assert {pid for pid, _ in root_collected_values} == set(sim.system.processes())
