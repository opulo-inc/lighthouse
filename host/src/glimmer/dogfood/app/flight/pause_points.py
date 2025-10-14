# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final, Literal

from .types import Placement
from .types.placement import (
    AlignedPlacement,
    AlignFailedPlacement,
    FedPlacement,
    FeedFailedPlacement,
    InitialPlacement,
    PickedPlacement,
    PickFailedPlacement,
    PlacedPlacement,
    is_failed,
)


@dataclass(kw_only=True)
class PausePoints:
    failed_pause_point: bool = field(init=False, default=False)
    # NOTE: We use a keyed dictionary for a few reasons, including making it easier for the client to lookup pause
    # points.
    placement_pause_points: dict[str, PlacementPausePoint] = field(init=False, default_factory=dict)
    part_pause_points: dict[str, PartPausePoint] = field(init=False, default_factory=dict)

    def set_failed_pause_point(self, *, enabled: bool):
        self.failed_pause_point = enabled

    def set_placement_pause_point(
        self,
        *,
        board_name: str,
        placement_name: str,
        phase: PausablePhase | AnyPhase,
        enabled: bool = True,
    ):
        if phase == "any":
            for phase_ in PausablePhase.__value__:
                self.set_placement_pause_point(
                    board_name=board_name,
                    placement_name=placement_name,
                    phase=phase_,
                    enabled=enabled,
                )
            return

        point = PlacementPausePoint(
            board_name=board_name,
            placement_name=placement_name,
            phase=phase,
        )

        if enabled:
            self.placement_pause_points[point.key] = point
        else:
            self.placement_pause_points.pop(point.key, None)

    def set_part_pause_point(
        self,
        *,
        part_name: str,
        phase: PausablePhase | AnyPhase,
        enabled: bool,
    ):
        if phase == "any":
            for phase_ in PausablePhase.__value__:
                self.set_part_pause_point(
                    part_name=part_name,
                    phase=phase_,
                    enabled=enabled,
                )
            return

        point = PartPausePoint(part_name=part_name, phase=phase)
        if enabled:
            self.part_pause_points[point.key] = point
        else:
            self.part_pause_points.pop(point.key, None)

    def match(self, placement: Placement):
        # Check for pause after failure first
        if self.failed_pause_point and is_failed(placement):
            return FailedPausePoint()

        # Then check placement-specific pause points
        key = PlacementPausePoint.create_key(placement)
        if point := self.placement_pause_points.get(key, None):
            return point

        # Then check part-specific pause points
        key = PartPausePoint.create_key(placement)
        if point := self.part_pause_points.get(key, None):
            return point

        return None


type PausablePhase = Literal["feed", "pick", "align", "place"]
type PlacementPhase = Literal["initial", "feed", "pick", "align", "place", "other"]
type AnyPhase = Literal["any"]
# https://microsoft.github.io/debug-adapter-protocol/specification#Events_Stopped
type PauseReason = Literal["step", "failed", "placement", "part"]


def placement_phase(placement: Placement) -> PlacementPhase:
    match placement:
        case InitialPlacement():
            return "initial"
        case FedPlacement() | FeedFailedPlacement():
            return "feed"
        case PickedPlacement() | PickFailedPlacement():
            return "pick"
        case AlignedPlacement() | AlignFailedPlacement():
            return "align"
        case PlacedPlacement():
            return "place"
        case _:
            return "other"


@dataclass(kw_only=True, frozen=True, slots=True)
class StepPausePoint:
    reason: Final[PauseReason] = "step"


@dataclass(kw_only=True, frozen=True, slots=True)
class FailedPausePoint:
    reason: Final[PauseReason] = "failed"


@dataclass(kw_only=True, frozen=True, slots=True)
class PlacementPausePoint:
    reason: Final[PauseReason] = "placement"
    board_name: str
    placement_name: str
    phase: PlacementPhase

    @property
    def key(self) -> str:
        return self.create_key(self)

    @staticmethod
    def create_key(src: PlacementPausePoint | Placement):
        match src:
            case PlacementPausePoint():
                return f"{src.board_name}:{src.placement_name}:{src.phase}"
            case _:
                phase = placement_phase(src)
                return f"{src.info.board_name}:{src.info.name}:{phase}"


@dataclass(kw_only=True, frozen=True, slots=True)
class PartPausePoint:
    reason: Final[PauseReason] = "part"
    part_name: str
    phase: PlacementPhase

    @property
    def key(self) -> str:
        return self.create_key(self)

    @staticmethod
    def create_key(src: PartPausePoint | Placement):
        match src:
            case PartPausePoint():
                return f"{src.part_name}:{src.phase}"
            case _:
                phase = placement_phase(src)
                return f"{src.info.part.name}:{phase}"


type PausePoint = StepPausePoint | FailedPausePoint | PlacementPausePoint | PartPausePoint
