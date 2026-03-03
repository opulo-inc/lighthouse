# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Final

from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app import job
from glimmer.pnp.board_pose import BoardPose

from .placement import Placement, PlacementState
from .timespan import Timespan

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

    timespan: Timespan | None = field(init=False, default=None)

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
