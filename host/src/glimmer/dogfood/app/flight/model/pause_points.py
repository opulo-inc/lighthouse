# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field

from glimmer.common.statemachine import StateEnum

from .last_action import LastAction, LastActionType
from .placement import Placement, PlacementState

# Types of pause points:
# - failed: something went wrong, automatically pause and wait for operation intervention - this is actually just
#     a placement pause point on any of the _FAILED states
# - placement: pause on a specific placement at a specific state (or any state?)
# - part: pause on any placement with a given part at a specific state
#
# Future:
# - feeder: pause on any placement with a given feeder at a specific state
# - conditional: pause when a specific, programmable condition is met?


class PausePointType(StateEnum):
    STARTED = enum.auto()
    FED = enum.auto()
    PICKED = enum.auto()
    ALIGNED = enum.auto()
    PLACED = enum.auto()
    DISCARDED = enum.auto()
    FAILED = enum.auto()


_ACTION_MAP = {
    LastActionType.STARTED_PLACEMENT: PausePointType.STARTED,
    LastActionType.FED: PausePointType.FED,
    LastActionType.FEED_FAILED: PausePointType.FED,
    LastActionType.PICKED: PausePointType.PICKED,
    LastActionType.PICK_FAILED: PausePointType.PICKED,
    LastActionType.ALIGNED: PausePointType.ALIGNED,
    LastActionType.ALIGN_FAILED: PausePointType.ALIGNED,
    LastActionType.PLACED: PausePointType.PLACED,
    LastActionType.DISCARDED: PausePointType.DISCARDED,
}
_FAILED_STATES = {
    PlacementState.FEED_FAILED,
    PlacementState.PICK_FAILED,
    PlacementState.ALIGN_FAILED,
}


@dataclass(slots=True, kw_only=True, repr=False)
class PausePoints:
    pause_points: set[PausePoint] = field(default_factory=set)
    pause_on_fail: bool = True

    def add(self, pause_point):
        self.pause_points.add(pause_point)

    def remove(self, pause_point):
        self.pause_points.remove(pause_point)

    def match(self, context: PauseContext) -> PausedOn | None:
        placement = context.placement

        if placement is None:
            return None

        pp = None

        if self.pause_on_fail and placement.state in _FAILED_STATES:
            pp = PausePoint(type=PausePointType.FAILED)

        if pp is None:
            for p in self.pause_points:
                if p.matches(context):
                    pp = p
                    break

        if pp is None:
            return None

        return PausedOn(
            pause_point=pp,
            last_action=context.last_action,
            placement=placement,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class PauseContext:
    last_action: LastAction
    placement: Placement | None = None


@dataclass(frozen=True, slots=True, kw_only=True)
class PausePoint:
    board: str | None = None
    placement: str | None = None
    part: str | None = None
    type: PausePointType | None = None

    def matches(self, context: PauseContext) -> bool:
        placement = context.placement

        if placement is None:
            return False

        return self.matches_values(
            board=placement.board.job.name,
            placement=placement.job.name,
            part=placement.part.name,
            type=context.last_action.type,
        )

    def matches_values(self, board: str, placement: str, part: str, type: LastActionType) -> bool:
        if self.board is not None and self.board != board:
            return False
        if self.placement is not None and self.placement != placement:
            return False
        if self.part is not None and self.part != part:
            return False
        if self.type is not None:
            mapped_type = _ACTION_MAP.get(type)
            if self.type != mapped_type:
                return False
        return True


@dataclass
class PausedOn:
    pause_point: PausePoint
    last_action: LastAction
    placement: Placement
