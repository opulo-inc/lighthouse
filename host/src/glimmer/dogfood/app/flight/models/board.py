# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Final

from glimmer.common.statemachine import InvalidStateError, StateEnum
from glimmer.dogfood.app import job
from glimmer.pnp.board_pose import BoardPose

from .last_action import LastAction, LastActionType
from .placement import Placement

if TYPE_CHECKING:
    from .flight import Flight


class BoardState(StateEnum):
    NOT_STARTED = enum.auto()
    IN_PROGRESS = enum.auto()
    DONE = enum.auto()


class BoardOutcome(StateEnum):
    SKIPPED = enum.auto()
    CANCELLED = enum.auto()
    PARTIALLY_COMPLETED = enum.auto()
    COMPLETED = enum.auto()


@dataclass(kw_only=True, slots=True, repr=False)
class Board:
    flight: Final[Flight]
    job: Final[job.Board]

    placements: dict[str, Placement] = field(default_factory=dict, repr=False)

    state: BoardState = field(init=False, default=BoardState.NOT_STARTED)
    outcome: BoardOutcome | None = field(init=False, default=None)

    def __post_init__(self):
        self.flight.boards[self.name] = self

        for job_placement in self.job.placeable_placements:
            Placement(flight=self.flight, board=self, job=job_placement)

    @property
    def name(self) -> str:
        return self.job.name

    @property
    def is_done(self) -> bool:
        return self.state == BoardState.DONE

    @property
    def is_all_placements_done(self) -> bool:
        return all(placement.is_done for placement in self.placements.values())

    @property
    def is_finishable(self) -> bool:
        return self.state == BoardState.IN_PROGRESS and self.is_all_placements_done

    @property
    def is_skippable(self) -> bool:
        return self.state == BoardState.NOT_STARTED

    @property
    def is_cancellable(self) -> bool:
        return self.state == BoardState.IN_PROGRESS

    @property
    def current_placement(self) -> Placement | None:
        if self.state != BoardState.IN_PROGRESS:
            return None

        for placement in self.placements.values():
            if not placement.is_done:
                return placement

        return None

    @property
    def pose(self) -> BoardPose:
        return self.job.pose

    def start(self):
        self.state = self.state.transition(BoardState.NOT_STARTED, BoardState.IN_PROGRESS)
        self.flight.last_action = LastAction(type=LastActionType.STARTED_BOARD, board=self.name)

    def finish(self):
        self.state = self.state.transition(
            BoardState.IN_PROGRESS,
            BoardState.DONE,
            (self.is_all_placements_done, "all placements must be done to complete board"),
        )

        self.outcome = (
            BoardOutcome.COMPLETED
            if all(placement.was_placed for placement in self.placements.values())
            else BoardOutcome.PARTIALLY_COMPLETED
        )
        self.flight.last_action = LastAction(type=LastActionType.FINISHED_BOARD, board=self.name)

    def try_cancel_or_skip(self):
        if self.is_skippable:
            self.skip()
        elif self.is_cancellable:
            self.cancel()

    def skip(self):
        if not self.is_skippable:
            msg = "can not skip a board that is already in progress or done"
            raise InvalidStateError(msg)

        for placement in self.placements.values():
            placement.skip()

        self.state = BoardState.DONE
        self.outcome = BoardOutcome.SKIPPED

    def cancel(self):
        if not self.is_cancellable:
            msg = "can not cancel a board that is not in progress"
            raise InvalidStateError(msg)

        if any(placement.is_cancellable for placement in self.placements.values()):
            msg = "can not cancel board with in-progress placements"
            raise InvalidStateError(msg)

        for placement in self.placements.values():
            if placement.is_skippable:
                placement.skip()
                continue

        self.state = BoardState.DONE
        self.outcome = BoardOutcome.CANCELLED

        self.flight.last_action = LastAction(
            type=LastActionType.CANCELLED_BOARD,
            board=self.name,
        )
