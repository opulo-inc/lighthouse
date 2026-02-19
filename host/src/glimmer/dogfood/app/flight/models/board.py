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
from .placement import Placement, PlacementState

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

        # NOTE: It is possible to reset earlier placements, so we have to be more careful here.
        #
        # Consider the following list of placements:
        #
        # -  P0: is "done"
        #  - P1: is "not started" (was "done", has been reset)
        #  - P2: is "in progress", has not been reset
        #  - P3: is "not started"
        #
        # P2 is the correct in progress placement. Naively returning the first "not started" placement would return P1,
        # while naively returning the last "not started" placement would return P3.
        #
        # Therefore, we have to check for last "in progress" placement first, and only if there is no "in progress"
        # placement do we return the first incomplete placement.
        #
        # TODO: This cleverness could be avoided with a "domain service"/"operations" module that handles cross model
        # where the current placement could instead be an explicit field.

        # Find the most recent non-complete, started placement.
        for placement in reversed(self.placements.values()):
            if not placement.is_done and placement.state != PlacementState.NOT_STARTED:
                return placement

        # Otherwise, find the first placement that isn't done.
        for placement in self.placements.values():
            if not placement.is_done:
                return placement

        return None

    @property
    def pose(self) -> BoardPose:
        return self.job.pose

    def _set_last_action(self, action_type: LastActionType):
        # NOTE: See note in `Placement._set_last_action` about mutating Flight from a child model.
        self.flight.last_action = LastAction(type=action_type, board=self.name)

    def start(self):
        self.state = self.state.transition(BoardState.NOT_STARTED, BoardState.IN_PROGRESS)
        self._set_last_action(LastActionType.STARTED_BOARD)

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
        self._set_last_action(LastActionType.FINISHED_BOARD)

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

        self._set_last_action(LastActionType.SKIPPED_BOARD)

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

        self._set_last_action(LastActionType.CANCELLED_BOARD)

    def reset(self):
        self.state = self.state.transition(BoardState.DONE, BoardState.NOT_STARTED)
        self.outcome = None

        for placement in self.placements.values():
            placement.reset()

        self._set_last_action(LastActionType.RESET_BOARD)

    # TODO: This could be eliminated with a "domain service"
    def handle_placement_reset(self):
        # If this is marked as done and one of our placements was reset, we need to soft-reset the board as well -
        # move it back to not_started and clear the outcome, but leave other placement states as-is.
        if not self.is_done:
            return

        if all(p.is_done for p in self.placements.values()):
            # If all placements are still done, we can stay done.
            return

        self.state = BoardState.NOT_STARTED
        self.outcome = None
