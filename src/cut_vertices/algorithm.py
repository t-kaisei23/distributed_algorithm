"""
Template algorithm implementation.

Replace MyAlgorithm, MyState, MyMessage, and MySignal with your own types.
"""
from enum import Enum
from dataclasses import dataclass, field
from typing import Sequence

from dapy.core import Algorithm, Event, Message, Pid, Signal, State


class WaitPoint(Enum):
    LOOP_BEGIN = "loop_begin"
    ASYNCHRONOUS_WAIT= "asynchronous_wait"
    LOOP_EXIT = "loop_exit"
    CONFIRMING = "confirming"

@dataclass(frozen=True)
class CutvState(State):
    """State of a process in the algorithm."""
    local_round:int = 0
    inf: set[Pid] = field(default_factory=set)
    new: set[Pid] = field(default_factory=set)
    com_with: set[Pid] = field(default_factory=set)
    routing_to:dict[Pid, Pid] = field(default_factory=dict)
    distance_to_root: dict[Pid, int] = field(default_factory=dict)
    same_component_pairs: set[frozenset[Pid]] = field(default_factory=set)
    is_root: bool = False
    wait_point: WaitPoint = WaitPoint.LOOP_BEGIN
    wait_counter: int = 0



@dataclass(frozen=True)
class CutvMessage(Message):
    """Message exchanged between processes."""
    value: set[Pid]
    


@dataclass(frozen=True)
class Start(Signal):
    """Local signal delivered to a process."""
    pass

@dataclass(frozen=True)
class CutvComplete(Signal):
    value: set[Pid]
    is_cut_vertex: bool = False

    

@dataclass(frozen=True)
class CutvAlgorithm(Algorithm[CutvState]):
    
    @property
    def name(self) -> str:
        return "Cut Vertices Algorithm"

    def initial_state(self, pid: Pid) -> CutvState:
        return CutvState(
            pid=pid,
            inf={pid},
            new={pid},
            com_with=set(self.system.topology.neighbors_of(pid)),
        )

    def _all_channels_in_same_bcc(self, state: CutvState) -> bool:
        channels = set(state.com_with)
        if len(channels) <= 1:
            return True

        adjacency = {channel: set() for channel in channels}
        for pair in state.same_component_pairs:
            if len(pair) != 2:
                continue
            a, b = tuple(pair)
            if a in adjacency and b in adjacency:
                adjacency[a].add(b)
                adjacency[b].add(a)

        start = next(iter(channels))
        seen = {start}
        stack = [start]
        while stack:
            node = stack.pop()
            for neighbor in adjacency[node]:
                if neighbor not in seen:
                    seen.add(neighbor)
                    stack.append(neighbor)
        return seen == channels

    def _initiate_cutv(self, old_state: CutvState) -> tuple[CutvState, Sequence[Event]]:
        new_state = old_state.cloned_with(
            is_root=True,
            local_round=old_state.local_round + 1)
        messages = [
            CutvMessage(target=com, sender=old_state.pid, value=old_state.new)
            for com in old_state.com_with
        ]
        new_state = new_state.cloned_with(
            new=set(),
            wait_point=WaitPoint.ASYNCHRONOUS_WAIT,
            wait_counter = len(old_state.com_with)
        )
        return new_state, messages

    def on_event(self, old_state: CutvState, event: Event) -> tuple[CutvState, Sequence[Event]]:
        match event:
            case Start():
                return self._initiate_cutv(old_state)
            case CutvMessage(_,sender,value):
                status = old_state.wait_point
                match status:
                    case WaitPoint.LOOP_BEGIN:
                        new_state = old_state.cloned_with(
                            local_round=old_state.local_round + 1)
                        messages = [
                            CutvMessage(target=com, sender=old_state.pid, value=old_state.new)
                            for com in old_state.com_with
                        ]
                        new_state = new_state.cloned_with(
                            new=set(),
                            wait_point=WaitPoint.ASYNCHRONOUS_WAIT,
                            wait_counter = len(old_state.com_with)
                        )
                        return new_state, messages
                    case WaitPoint.ASYNCHRONOUS_WAIT:
                        new_state = old_state
                        if len(value) == 0:
                            new_state = new_state.cloned_with(
                                com_with=old_state.com_with - {sender},
                                wait_counter = old_state.wait_counter - 1
                            )
                        else: 
                            aux = value - (old_state.inf | old_state.new)
                            same_component_pairs = old_state.same_component_pairs
                            for id in value:
                                if id not in (old_state.inf | old_state.new):
                                    new_state = new_state.cloned_with(
                                        routing_to=old_state.routing_to | {id: sender},
                                        distance_to_root=old_state.distance_to_root | {id: old_state.local_round}
                                    )
                                elif (
                                    id in old_state.routing_to
                                    and old_state.routing_to[id] != sender
                                    and id in old_state.distance_to_root
                                    and old_state.local_round
                                    in {
                                        old_state.distance_to_root[id],
                                        old_state.distance_to_root[id] + 1,
                                    }
                                ):
                                    same_component_pairs = same_component_pairs | {
                                        frozenset({old_state.routing_to[id], sender})
                                    }
                            new_state = new_state.cloned_with(
                                new=old_state.new | aux,
                                same_component_pairs=same_component_pairs,
                            )
                        new_state = new_state.cloned_with(
                            wait_counter = old_state.wait_counter - 1
                        )
                        if new_state.wait_counter == 0:
                            next_status = (
                                WaitPoint.CONFIRMING
                                if len(new_state.new) == 0
                                else WaitPoint.LOOP_BEGIN
                            )
                            new_state = new_state.cloned_with(
                                inf=new_state.inf | new_state.new,
                                wait_point=next_status,
                                wait_counter=0 if next_status == WaitPoint.CONFIRMING else len(new_state.com_with)
                            )
                            if next_status == WaitPoint.CONFIRMING:
                                all_same_bcc = self._all_channels_in_same_bcc(new_state)
                                return new_state, [
                                    CutvComplete(
                                        target=old_state.pid,
                                        value=new_state.inf,
                                        is_cut_vertex=not all_same_bcc,
                                    )
                                ]
                            return new_state, [Start(target=old_state.pid)]

                        return new_state, []
                    case WaitPoint.LOOP_EXIT:
                        return old_state, []
                    case WaitPoint.CONFIRMING:
                        return old_state, []

            case CutvComplete(_, value, is_cut_vertex):
                print(
                    f"Process {old_state.pid} cut_vertex={is_cut_vertex} "
                    f"channels_same_bcc={not is_cut_vertex}"
                )
                return old_state.cloned_with(
                    inf=value,
                    wait_point=WaitPoint.CONFIRMING,
                    wait_counter=0,
                ), []

        raise NotImplementedError(
            f"Event {type(event).__name__} not handled by {self.name}"
        )
