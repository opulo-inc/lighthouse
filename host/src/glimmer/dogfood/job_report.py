# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import dataclasses
import time
import typing
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

import pydantic
from ulid import ULID

from glimmer.common import app_paths
from glimmer.common.canvas2d import IImageBitmap, SupportsToImage
from glimmer.common.dataclasses_ext import DataclassInstance
from glimmer.common.geometry import Angle, OBBox2, Vec2, Vec3
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.placement_pose import PlacementPose

from .job_config import JobConfig


@dataclass
class JobReport:
    config: JobConfig

    ulid: str = field(default_factory=lambda: str(ULID())[:10], init=False)
    timeline: list[TimelineItem] = field(default_factory=list, init=False)

    def add(self, item: TimelineItem):
        n = len(self.timeline)
        item = _save_image_attachments(item, lambda field_name: self.working_directory() / f"{n:03d}-{field_name}.png")
        self.timeline.append(item)

    def working_directory(self) -> Path:
        path = app_paths.state() / "reports" / f"{self.ulid}"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def serialize(self):
        adapter = pydantic.TypeAdapter(JobReport)
        json_data = adapter.dump_json(self, indent=2, serialize_as_any=True)
        return json_data


@dataclass(frozen=True, kw_only=True, slots=True)
class TimelineItem:
    type: str = field(init=False, default="unknown")
    timestamp: int = field(init=False, default_factory=lambda: time.time_ns() // 1_000_000)


@dataclass(frozen=True, kw_only=True, slots=True)
class SavedImageAttachment:
    path: Path


type ImageAttachment = IImageBitmap | SupportsToImage | SavedImageAttachment


def _save_image_attachments[T: DataclassInstance](instance: T, dest: Callable[[str], Path]) -> T:
    hints = typing.get_type_hints(instance.__class__)
    for field_ in dataclasses.fields(instance):
        field_name = field_.name
        field_type = hints.get(field_name, field_.type)
        if field_type is ImageAttachment:
            value = getattr(instance, field_name)

            if not isinstance(value, SavedImageAttachment):
                image_dest = dest(field_name)
                value.to_image().save(image_dest)
                instance = dataclasses.replace(instance, **{field_name: SavedImageAttachment(path=image_dest)})

    return instance


@dataclass(frozen=True, kw_only=True, slots=True)
class MechanicallyHomed(TimelineItem):
    type: str = field(init=False, default="mechanically_homed")


@dataclass(frozen=True, kw_only=True, slots=True)
class VisuallyHomed(TimelineItem):
    type: str = field(init=False, default="visually_homed")
    image: ImageAttachment
    starting_position: Vec2
    final_position: Vec2


@dataclass(frozen=True, kw_only=True, slots=True)
class CalibratedNozzleOffset(TimelineItem):
    type: str = field(init=False, default="calibrated_nozzle_offset")
    nozzle: str
    image: ImageAttachment
    starting_position: Vec2
    final_position: Vec2


@dataclass(frozen=True, kw_only=True, slots=True)
class SetFeederPickXYZ(TimelineItem):
    type: str = field(init=False, default="set_feeder_pick_xyz")
    feeder_name: str
    pick_xyz: Vec3


@dataclass(frozen=True, kw_only=True, slots=True)
class MeasuredFiducial(TimelineItem):
    type: str = field(init=False, default="measured_fiducial")
    board_name: str
    fiducial_reference: str
    image: ImageAttachment
    starting_position: Vec2
    final_position: Vec2


@dataclass(frozen=True, kw_only=True, slots=True)
class MeasuredBoardPose(TimelineItem):
    type: str = field(init=False, default="measured_board_pose")
    board_name: str
    board_pose: BoardPose


@dataclass(frozen=True, kw_only=True, slots=True)
class StartedBoard(TimelineItem):
    type: str = field(init=False, default="started_board")
    board_name: str
    board_pose: BoardPose


@dataclass(frozen=True, kw_only=True, slots=True)
class FinishedBoard(TimelineItem):
    type: str = field(init=False, default="finished_board")
    board_name: str


@dataclass(frozen=True, kw_only=True, slots=True)
class StartedPlacement(TimelineItem):
    type: str = field(init=False, default="started_placement")
    board_name: str
    placement_reference: str
    placement_pose: PlacementPose


@dataclass(frozen=True, kw_only=True, slots=True)
class FinishedPlacement(TimelineItem):
    type: str = field(init=False, default="finished_placement")
    board_name: str
    placement_reference: str


@dataclass(frozen=True, kw_only=True, slots=True)
class FedPart(TimelineItem):
    type: str = field(init=False, default="fed_part")
    board_name: str
    placement_reference: str
    feeder_name: str
    pick_xyz: Vec3


@dataclass(frozen=True, kw_only=True, slots=True)
class PickedPart(TimelineItem):
    type: str = field(init=False, default="picked_part")
    board_name: str
    placement_reference: str
    feeder_name: str
    pick_xyz: Vec3
    nozzle: str


# TODO: PartAlignmentResult is just the *last* alignment result for a part, there's typically two or three. Right now,
# align_part() only returns the last result so this just stores that. We should expand this to include a timeline of
# alignments.
@dataclass(frozen=True, kw_only=True, slots=True)
class VisuallyAlignedPart(TimelineItem):
    type: str = field(init=False, default="visually_aligned_part")
    board_name: str
    placement_reference: str
    nozzle: str
    image: ImageAttachment
    target_rotation: Angle
    nozzle_position: Vec2
    nozzle_rotation: Angle
    measured: OBBox2


@dataclass(frozen=True, kw_only=True, slots=True)
class NonvisuallyAlignedPart(TimelineItem):
    type: str = field(init=False, default="nonvisually_aligned_part")
    board_name: str
    placement_reference: str
    nozzle: str
    target_rotation: Angle
    nozzle_position: Vec2
    nozzle_rotation: Angle


@dataclass(frozen=True, kw_only=True, slots=True)
class PlacedPart(TimelineItem):
    type: str = field(init=False, default="placed_part")
    board_name: str
    placement_reference: str
    nozzle: str
    place_xyz: Vec3


@dataclass(frozen=True, kw_only=True, slots=True)
class Parked(TimelineItem):
    type: str = field(init=False, default="parked")
