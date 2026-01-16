# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final, Literal

from .models import PlacementState

# Types of pause points:
# - failed: something went wrong, automatically pause and wait for operation intervention - this is actually just
#     a placement pause point on any of the _FAILED states
# - placement: pause on a specific placement at a specific state (or any state?)
# - part: pause on any placement with a given part at a specific state
#
# Future:
# - feeder: pause on any placement with a given feeder at a specific state
# - conditional: pause when a specific, programmable condition is met?

type PauseableState = Literal[
    # These states are handled by "review start"
    PlacementState.STARTED,
    # These states are handled by "review feed"
    PlacementState.FEED_FAILED,
    PlacementState.FED,
    # These states are handled by "review pick"
    PlacementState.PICK_FAILED,
    PlacementState.PICKED,
    # These states are handled by "review align"
    PlacementState.ALIGN_FAILED,
    PlacementState.ALIGNED,
    # These states are handled by "review place"
    PlacementState.PLACED,
    # These states are handled by "review discarded"
    PlacementState.DISCARDED,
    # These states are handled by "review complete"
    PlacementState.CANCELLED,
    PlacementState.COMPLETED,
]

FAILED_STATES: Final = {
    PlacementState.FEED_FAILED,
    PlacementState.PICK_FAILED,
    PlacementState.ALIGN_FAILED,
}


@dataclass(slots=True, kw_only=True, repr=False)
class PausePoints:
    pause_points: set[PausePoint] = field(default_factory=set)
    pause_on_fail: bool = True

    def add(
        self,
        *,
        board: str | None = None,
        placement: str | None = None,
        part: str | None = None,
        state: PauseableState | None = None,
    ) -> PausePoint:
        pp = PausePoint(board=board, placement=placement, part=part, state=state)
        self.pause_points.add(pp)
        return pp

    def remove(
        self,
        *,
        board: str | None = None,
        placement: str | None = None,
        part: str | None = None,
        state: PauseableState | None = None,
    ) -> None:
        pp = PausePoint(board=board, placement=placement, part=part, state=state)
        self.pause_points.remove(pp)

    def matches(self, board: str, placement: str, part: str, state: PlacementState) -> PausePoint | FailurePoint | None:
        if self.pause_on_fail and state in FAILED_STATES:
            return FailurePoint(board=board, placement=placement, part=part, state=state)

        for pp in self.pause_points:
            if pp.matches(board=board, placement=placement, part=part, state=state):
                return pp

        return None


@dataclass(frozen=True, slots=True, kw_only=True)
class PausePoint:
    board: str | None = None
    placement: str | None = None
    part: str | None = None
    state: PauseableState | None = None

    def matches(self, board: str, placement: str, part: str, state: PlacementState) -> bool:
        if self.board is not None and self.board != board:
            return False
        if self.placement is not None and self.placement != placement:
            return False
        if self.part is not None and self.part != part:
            return False
        if self.state is not None and self.state != state:  # noqa: SIM103
            return False
        return True


@dataclass(frozen=True, slots=True, kw_only=True)
class FailurePoint:
    board: str
    placement: str
    part: str
    state: PlacementState
