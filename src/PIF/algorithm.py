"""
Template algorithm implementation.

Replace MyAlgorithm, MyState, MyMessage, and MySignal with your own types.
"""

from dataclasses import dataclass, field 
from typing import Sequence
from dapy.core import Algorithm, Event, Message, Pid, Signal, State


@dataclass(frozen=True)
class PIFState(State):
    """State of a process in the algorithm."""
    parent: Pid | None = None
    children: set[Pid] = field(default_factory=set)
    expected_messages: int | None = None
    pass



@dataclass(frozen=True)
class PIFMessage(Message):
    """Message exchanged between processes."""
    status: str
    value: set[Pid] = field(default_factory=set)



@dataclass(frozen=True)
class Start(Signal):
    """Local signal delivered to a process."""

    # Add your signal fields here
    pass

@dataclass(frozen=True)
class PIFComplete(Signal):
    """Signal indicating this process has completed its part in the algorithm."""

    value: set[Pid] = field(default_factory=set)    

@dataclass(frozen=True)
class PIFAlgorithm(Algorithm[PIFState]):
    """Describe your algorithm here."""

    def initial_state(self, pid: Pid) -> PIFState:
        return PIFState(pid=pid)

    def on_event(self, old_state: PIFState, event: Event) -> tuple[PIFState, Sequence[Event]]:
        # Implement your algorithm logic here
        new_state = old_state
        new_events: list[Event] = []
        return new_state, new_events
