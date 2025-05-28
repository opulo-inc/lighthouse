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

from .job_config import JobConfig


@dataclass
class JobReport:
    config: JobConfig
    timeline: list[TimelineItem] = field(default_factory=list)

    def add_item(self, item: TimelineItem):
        self.timeline.append(item)

    def add_board_started(self, board_name: str, board_pose: BoardPose):
        self.add_item(BoardStartedItem(board_name=board_name, board_pose=board_pose))

    def add_board_finished(self, board_name: str):
        self.add_item(BoardFinishedItem(board_name=board_name))

    def add_placement_started(self, board_name: str, placement_reference: str, *, placement_pose: PlacementPose):
        self.add_item(
            PlacementStartedItem(
                board_name=board_name, placement_reference=placement_reference, placement_pose=placement_pose
            )
        )

    def add_placement_finished(self, board_name: str, placement_reference: str):
        self.add_item(PlacementFinishedItem(board_name=board_name, placement_reference=placement_reference))

    def add_feed(self, *, board_name: str, placement_reference: str, feeder_name: str, pick_xyz: Vec3):
        self.add_item(
            FeedItem(
                board_name=board_name,
                placement_reference=placement_reference,
                feeder_name=feeder_name,
                pick_xyz=pick_xyz,
            )
        )

    def add_pick(self, board_name: str, placement_reference: str, nozzle: str, feeder_name: str, pick_xyz: Vec3):
        self.add_item(
            PickItem(
                board_name=board_name,
                placement_reference=placement_reference,
                nozzle=nozzle,
                feeder_name=feeder_name,
                pick_xyz=pick_xyz,
            )
        )

    # TODO: Collect the final part pose captured by PickAndPlace.
    def add_visual_align(self, board_name: str, placement_reference: str, nozzle: str, result: PartAlignmentResult):
        self.add_item(
            VisualAlignItem(
                board_name=board_name,
                placement_reference=placement_reference,
                nozzle=nozzle,
                result=result,
            )
        )

    def add_nonvisual_align(self, board_name: str, placement_reference: str, nozzle: str):
        self.add_item(NonvisualAlignItem(board_name=board_name, placement_reference=placement_reference, nozzle=nozzle))

    def add_place(self, board_name: str, placement_reference: str, nozzle: str, place_xyz: Vec3):
        self.add_item(
            PlaceItem(
                board_name=board_name,
                placement_reference=placement_reference,
                nozzle=nozzle,
                place_xyz=place_xyz,
            )
        )

    def add_park(self):
        self.add_item(ParkItem())


@dataclass(frozen=True, kw_only=True, slots=True)
class TimelineItem:
    type: ClassVar[str]
    timestamp: int = field(init=False, default_factory=lambda: time.time_ns() // 1_000_000)


@dataclass(frozen=True, kw_only=True, slots=True)
class BoardStartedItem(TimelineItem):
    type: ClassVar[str] = "board_started"
    board_name: str
    board_pose: BoardPose


@dataclass(frozen=True, kw_only=True, slots=True)
class BoardFinishedItem(TimelineItem):
    type: ClassVar[str] = "board_finished"
    board_name: str


@dataclass(frozen=True, kw_only=True, slots=True)
class _PlacementBaseItem(TimelineItem):
    board_name: str
    placement_reference: str


@dataclass(frozen=True, kw_only=True, slots=True)
class PlacementStartedItem(_PlacementBaseItem):
    type: ClassVar[str] = "placement_started"
    placement_pose: PlacementPose


@dataclass(frozen=True, kw_only=True, slots=True)
class PlacementFinishedItem(_PlacementBaseItem):
    type: ClassVar[str] = "placement_finished"


@dataclass(frozen=True, kw_only=True, slots=True)
class FeedItem(_PlacementBaseItem):
    type: ClassVar[str] = "feed"
    feeder_name: str
    pick_xyz: Vec3


@dataclass(frozen=True, kw_only=True, slots=True)
class PickItem(_PlacementBaseItem):
    type: ClassVar[str] = "pick"
    feeder_name: str
    pick_xyz: Vec3
    nozzle: str


@dataclass(frozen=True, kw_only=True, slots=True)
class VisualAlignItem(_PlacementBaseItem):
    type: ClassVar[str] = "visual_align"
    result: PartAlignmentResult
    nozzle: str


@dataclass(frozen=True, kw_only=True, slots=True)
class NonvisualAlignItem(_PlacementBaseItem):
    type: ClassVar[str] = "nonvisual_align"
    nozzle: str


@dataclass(frozen=True, kw_only=True, slots=True)
class PlaceItem(_PlacementBaseItem):
    type: ClassVar[str] = "place"
    nozzle: str
    place_xyz: Vec3


@dataclass(frozen=True, kw_only=True, slots=True)
class ParkItem(TimelineItem):
    type: ClassVar[str] = "park"
