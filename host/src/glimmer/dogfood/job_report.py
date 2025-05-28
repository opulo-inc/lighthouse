# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import time
from dataclasses import dataclass, field
from typing import ClassVar

from glimmer.common.geometry import Vec3
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.part_alignment import PartAlignmentResult
from glimmer.pnp.placement_pose import PlacementPose
from glimmer.pnp.visual_seeker import VisualSeekResult

from .job_config import JobConfig


@dataclass
class JobReport:
    config: JobConfig
    timeline: list[TimelineItem] = field(default_factory=list)

    def add(self, item: TimelineItem):
        self.timeline.append(item)


@dataclass(frozen=True, kw_only=True, slots=True)
class TimelineItem:
    type: ClassVar[str]
    timestamp: int = field(init=False, default_factory=lambda: time.time_ns() // 1_000_000)


@dataclass(frozen=True, kw_only=True, slots=True)
class MechanicallyHomed(TimelineItem):
    type: ClassVar[str] = "mechanically_homed"


@dataclass(frozen=True, kw_only=True, slots=True)
class VisuallyHomed(TimelineItem):
    type: ClassVar[str] = "visually_homed"
    result: VisualSeekResult


@dataclass(frozen=True, kw_only=True, slots=True)
class CalibratedNozzleOffset(TimelineItem):
    type: ClassVar[str] = "calibrated_nozzle_offset"
    nozzle: str
    result: VisualSeekResult


@dataclass(frozen=True, kw_only=True, slots=True)
class SetFeederPickXYZ(TimelineItem):
    type: ClassVar[str] = "set_feeder_pick_xyz"
    feeder_name: str
    pick_xyz: Vec3


@dataclass(frozen=True, kw_only=True, slots=True)
class MeasuredFiducial(TimelineItem):
    type: ClassVar[str] = "measured_fiducial"
    board_name: str
    fiducial_reference: str
    result: VisualSeekResult


@dataclass(frozen=True, kw_only=True, slots=True)
class MeasuredBoardPose(TimelineItem):
    type: ClassVar[str] = "measured_board_pose"
    board_name: str
    board_pose: BoardPose


@dataclass(frozen=True, kw_only=True, slots=True)
class StartedBoard(TimelineItem):
    type: ClassVar[str] = "started_board"
    board_name: str
    board_pose: BoardPose


@dataclass(frozen=True, kw_only=True, slots=True)
class FinishedBoard(TimelineItem):
    type: ClassVar[str] = "finished_board"
    board_name: str


@dataclass(frozen=True, kw_only=True, slots=True)
class StartedPlacement(TimelineItem):
    type: ClassVar[str] = "started_placement"
    board_name: str
    placement_reference: str
    placement_pose: PlacementPose


@dataclass(frozen=True, kw_only=True, slots=True)
class FinishedPlacement(TimelineItem):
    type: ClassVar[str] = "finished_placement"
    board_name: str
    placement_reference: str


@dataclass(frozen=True, kw_only=True, slots=True)
class FedPart(TimelineItem):
    type: ClassVar[str] = "fed_part"
    board_name: str
    placement_reference: str
    feeder_name: str
    pick_xyz: Vec3


@dataclass(frozen=True, kw_only=True, slots=True)
class PickedPart(TimelineItem):
    type: ClassVar[str] = "picked_part"
    board_name: str
    placement_reference: str
    feeder_name: str
    pick_xyz: Vec3
    nozzle: str


@dataclass(frozen=True, kw_only=True, slots=True)
class VisuallyAlignedPart(TimelineItem):
    type: ClassVar[str] = "visually_aligned_part"
    board_name: str
    placement_reference: str
    result: PartAlignmentResult
    nozzle: str


@dataclass(frozen=True, kw_only=True, slots=True)
class NonvisuallyAlignedPart(TimelineItem):
    type: ClassVar[str] = "nonvisually_aligned_part"
    board_name: str
    placement_reference: str
    nozzle: str


@dataclass(frozen=True, kw_only=True, slots=True)
class PlacedPart(TimelineItem):
    type: ClassVar[str] = "placed_part"
    board_name: str
    placement_reference: str
    nozzle: str
    place_xyz: Vec3


@dataclass(frozen=True, kw_only=True, slots=True)
class Parked(TimelineItem):
    type: ClassVar[str] = "parked"
