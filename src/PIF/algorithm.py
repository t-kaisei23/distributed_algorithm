"""
Template algorithm implementation.

Replace MyAlgorithm, MyState, MyMessage, and MySignal with your own types.
"""

from dataclasses import dataclass, field
from typing import Sequence
from dapy.core import Algorithm, Event, Message, Pid, Signal, State
from enum import Enum
from random import randint

class MessageType(Enum):
    """Enum for message types."""
    GO = "Go"
    BACK = "Back"


@dataclass(frozen=True)
class PIFState(State):
    """State of a process in the algorithm."""
    parent: Pid | None = None
    children: set[Pid] = field(default_factory=set)
    expected_messages: int | None = None
    value: int = 0
    collected_values: set[tuple[Pid, int]] = field(default_factory=set)



@dataclass(frozen=True)
class PIFMessage(Message):
    """Message exchanged between processes."""
    status: MessageType | None = None
    value: str | set[tuple[Pid, int]] = field(default_factory=set)
    



@dataclass(frozen=True)
class PIFStart(Signal):
    """Local signal delivered to a process."""

    # Add your signal fields here
    pass

@dataclass(frozen=True)
class PIFComplete(Signal):
    """Signal indicating this process has completed its part in the algorithm."""

    value: set[tuple[Pid, int]] = field(default_factory=set)    

@dataclass(frozen=True)
class PIFAlgorithm(Algorithm[PIFState]):
    """Describe your algorithm here."""

    @property
    def name(self) -> str:
        return "PIF Algorithm"

    def initial_state(self, pid: Pid) -> PIFState:
        return PIFState(pid=pid, value=randint(1, 100))

    def on_event(self, old_state: PIFState, event: Event) -> tuple[PIFState, Sequence[Event]]:
        neighbors = self.system.topology.neighbors_of(old_state.pid)
        match event:
            case PIFStart(_):
                return self._initiate_PIF(old_state, value={old_state.pid}, data="")
            case PIFMessage(_, sender, MessageType.GO, data):
                if old_state.parent is None:
                    new_state = old_state.cloned_with(
                        parent=sender,
                        children=set(),
                        expected_messages=len(neighbors) - 1,
                        collected_values=set(),
                    )
                    if new_state.expected_messages == 0:
                        messages = [
                            PIFMessage(
                                sender=old_state.pid,
                                target=new_state.parent,
                                status=MessageType.BACK,
                                value={(old_state.pid, old_state.value)},
                            )
                        ]
                    else:
                        messages = [
                            PIFMessage(
                                sender=old_state.pid,
                                target=neighbor,
                                status=MessageType.GO,
                                value=data,
                            )
                            for neighbor in neighbors
                            if neighbor != sender
                        ]
                    return new_state, messages
                else:
                    messages = [
                        PIFMessage(
                            sender=old_state.pid,
                            target=sender,
                            status=MessageType.BACK,
                            value=set(),
                        )
                    ]
                    return old_state, messages
            case PIFMessage(_, sender, MessageType.BACK, value_set):
                new_state = old_state.cloned_with(
                    expected_messages=old_state.expected_messages - 1,
                    collected_values=old_state.collected_values | value_set,
                )
                if len(value_set) > 0:
                    new_state = new_state.cloned_with(
                        children=new_state.children | {sender},
                    )
                if new_state.expected_messages == 0:
                    aggregated_values = new_state.collected_values | {
                        (old_state.pid, old_state.value)
                    }
                    new_state = new_state.cloned_with(collected_values=aggregated_values)
                    if new_state.parent != old_state.pid:
                        messages = [
                            PIFMessage(
                                sender=old_state.pid,
                                target=new_state.parent,
                                status=MessageType.BACK,
                                value=aggregated_values,
                            )
                        ]
                        return new_state, messages
                    else:
                        complete_signal = PIFComplete(
                            target=old_state.pid,
                            value=aggregated_values,
                        )
                        return new_state, [complete_signal]
                return new_state, []
            case PIFComplete(_, value):
                print(f"Process {old_state.pid} completed PIF with value {value}")
                return old_state, []
            case _:
                raise NotImplementedError(
                    f"Event {type(event).__name__} not handled by {self.name}"
                )

    def _initiate_PIF(self, state: PIFState, value: set[Pid], data: str) -> tuple[PIFState, Sequence[Event]]:
        neighbors = self.system.topology.neighbors_of(state.pid)
        new_state = state.cloned_with(
            parent=state.pid,
            children=set(),
            expected_messages=len(neighbors),
            collected_values=set(),
        )
        if new_state.expected_messages == 0:
            complete_values = {(state.pid, state.value)}
            new_state = new_state.cloned_with(collected_values=complete_values)
            complete_signal = PIFComplete(
                target=state.pid,
                value=complete_values,
            )
            return new_state, [complete_signal]
        messages = [
            PIFMessage(
                sender=state.pid,
                target=neighbor,
                status=MessageType.GO,
                value=data,
            )
            for neighbor in neighbors
        ]
        return new_state, messages
