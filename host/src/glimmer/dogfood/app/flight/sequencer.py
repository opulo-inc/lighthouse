# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Generator
from dataclasses import dataclass, field
from typing import Literal

from loglady import Logger

from glimmer.common import logging
from glimmer.dogfood.framework.statemachine import InvalidStateError, StateEnum

from .actions import Actions
from .repository import Repository
from .types import Board, Placement
from .types.placement import (
    AlignedPlacement,
    AlignFailedPlacement,
    AligningPlacement,
    CancelledPlacement,
    DiscardedPlacement,
    DiscardingPlacement,
    FedPlacement,
    FeedFailedPlacement,
    FeedingPlacement,
    InitialPlacement,
    PickedPlacement,
    PickFailedPlacement,
    PickingPlacement,
    PlacedPlacement,
    PlacingPlacement,
    is_failed,
)


class State(StateEnum):
    NOT_STARTED = enum.auto()
    RUNNING = enum.auto()
    PAUSED = enum.auto()
    RESUMING = enum.auto()
    COMPLETED = enum.auto()


@dataclass(kw_only=True)
class Sequencer:
    State = State

    repository: Repository = field(repr=False)
    actions: Actions = field(repr=False)

    state: State = field(init=False, default=State.NOT_STARTED)

    pause_after_next: bool = field(init=False, default=False)
    pause_after_failure: bool = field(init=False, default=False)
    placement_pause_points: set[PlacementPausePointKey] = field(init=False, default_factory=set)
    part_pause_points: set[PartPausePointKey] = field(init=False, default_factory=set)

    log: Logger = field(
        default_factory=lambda: logging.bind(prefix="flight.sequencer"),
        init=False,
        repr=False,
        hash=False,
    )

    @property
    def completed(self) -> bool:
        return self.state == State.COMPLETED

    @property
    def paused(self) -> bool:
        return self.state == State.PAUSED

    @property
    def running(self) -> bool:
        return self.state == State.RUNNING

    def resume(self):
        if self.state == State.PAUSED:
            self.state = self.state.transition(State.PAUSED, State.RESUMING)

    def step_once(self) -> State:
        self.log.debug("entered step_once()", state=self.state.value)

        match self.state:
            case State.NOT_STARTED:
                self.state = State.RUNNING
                self.log.info("moved from not_started to running")
                return self.state
            case State.COMPLETED:
                self.log.info("completed, returning")
                return self.state
            case State.PAUSED:
                self.log.error("paused, raising")
                msg = "step() called while paused"
                raise InvalidStateError(msg)
            case State.RUNNING | State.RESUMING:
                pass

        # Fetch the current board and placement. If it's None, that means that job is complete.
        board_and_placement = self.repository.current_board_and_placement

        if board_and_placement is None:
            self.log.info("no current board & placement, completed")
            self.state = State.COMPLETED
            return self.state

        board, placement = board_and_placement

        self.log.info(
            "working on",
            board=board.name,
            board_state=board.state.value,
            placement=placement.info.name,
            placement_state=type(placement),
        )

        # Run the next action based on the state of the board and placement.
        match board.state:
            case Board.State.NOT_STARTED:
                self.actions.start_board(board)
            case Board.State.IN_PROGRESS:
                match placement:
                    case InitialPlacement():
                        self.actions.feed(placement)
                    case FeedingPlacement():
                        pass
                    case FeedFailedPlacement():
                        self.actions.cancel_placement(placement)
                    case FedPlacement():
                        self.actions.pick(placement)
                    case PickingPlacement():
                        pass
                    case PickFailedPlacement():
                        self.actions.cancel_placement(placement)
                    case PickedPlacement():
                        self.actions.align(placement)
                    case AligningPlacement():
                        pass
                    case AlignFailedPlacement():
                        self.actions.cancel_placement(placement)
                    case AlignedPlacement():
                        self.actions.place(placement)
                    case PlacingPlacement():
                        pass
                    case DiscardingPlacement():
                        pass
                    case DiscardedPlacement():
                        self.actions.cancel_placement(placement)
                    case PlacedPlacement() | CancelledPlacement():
                        pass
            case Board.State.COMPLETED | Board.State.CANCELLED:
                pass

        # Grab the updated board and placement state and check it against any pause points.
        board = self.repository.get_board(board.name)
        placement = self.repository.get_placement(placement.info.board_name, placement.info.name)

        if self._check_pause_points(board, placement):
            self.state = State.PAUSED

        return self.state

    def _check_pause_points(self, board: Board, placement: Placement):
        if self.pause_after_next:
            self.log.info("pause after next requested, pausing")
            self.pause_after_next = False
            return True

        # Check for pause after failure first
        if self.pause_after_failure and is_failed(placement):
            self.log.info("pausing after failure")
            return True

        # Then check placement-specific pause points
        key = placement_pause_point_key(placement)
        if key in self.placement_pause_points:
            self.log.info("pausing on placement-specific pause point", pause_point=key)
            return True

        # Then check part-specific pause points
        key = placement_part_pause_point_key(placement)
        if key in self.part_pause_points:
            self.log.info("pausing on part-specific pause point", pause_point=key)
            return True

        self.log.debug("no pause points matched, not pausing")
        return False

    def step_until_complete(self) -> Generator[State]:
        if self.paused:
            self.resume()

        while not self.completed:
            yield self.step_once()

    def step_until_paused(self) -> Generator[State]:
        if self.paused:
            self.resume()

        while not self.paused and not self.completed:
            yield self.step_once()

    def set_placement_pause_point(
        self, *, board_name: str, placement_name: str, phase: PlacementPhase, enabled: bool = True
    ):
        key = (board_name, placement_name, phase)
        if enabled:
            self.placement_pause_points.add(key)
        else:
            self.placement_pause_points.discard(key)

    def set_part_pause_point(self, *, part_name: str, phase: PlacementPhase, enabled: bool):
        key = (part_name, phase)
        if enabled:
            self.part_pause_points.add(key)
        else:
            self.part_pause_points.discard(key)


type PlacementPhase = Literal["feed", "pick", "align", "place"]


def placement_phase(placement: Placement) -> PlacementPhase | None:
    match placement:
        case FedPlacement() | FeedFailedPlacement():
            return "feed"
        case PickedPlacement() | PickFailedPlacement():
            return "pick"
        case AlignedPlacement() | AlignFailedPlacement():
            return "align"
        case PlacedPlacement():
            return "place"
        case _:
            return None


type PlacementPausePointKey = tuple[str, str, PlacementPhase | None]


def placement_pause_point_key(placement: Placement):
    return (placement.info.board_name, placement.info.name, placement_phase(placement))


type PartPausePointKey = tuple[str, PlacementPhase | None]


def placement_part_pause_point_key(placement: Placement):
    return (placement.info.part.name, placement_phase(placement))
