# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import dataclasses
import time
import typing
from collections.abc import Callable
from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

import pydantic
from ulid import ULID

from glimmer.common import app_paths, dataclasses_ext, json_seq
from glimmer.common.canvas2d import IImageBitmap, SupportsToImage
from glimmer.common.canvas2d.types import SupportsImageEncoding
from glimmer.common.geometry import Angle, OBBox2, Vec2, Vec3
from glimmer.common.geometry.camera_pose import CameraPose
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.part_alignment import PartAlignmentResult
from glimmer.pnp.placement_pose import PlacementPose
from glimmer.pnp.visual_seeker import VisualSeekResult
from glimmer.vision import Checkpoint, VisionImage

from .config import Config
from .job_config import JobConfig, PartConfig


@dataclass(kw_only=True)
class JobReport:
    config: Config

    ulid: str = field(default_factory=lambda: str(ULID())[:10], init=False)
    timeline: list[TimelineItem] = field(default_factory=list, init=False)

    # TODO: Make "config" it's own timeline item.
    def __post_init__(self):
        self._save_config()

    def add(self, item: TimelineItem):
        n = len(self.timeline)
        item = _save_image_attachments(
            instance=item,
            destination=self.path,
            get_image_filename=lambda field_name: f"{n:03d}-{field_name}.png",
        )
        self._save_timeline_item(item)
        self.timeline.append(item)

    @cached_property
    def path(self) -> Path:
        path = app_paths.state() / "reports" / f"{self.ulid}"
        path.mkdir(parents=True, exist_ok=True)
        return path

    def _save_config(self):
        serialized = self._serialize(JobConfig, self.config)
        config_dest = self.path / "config.json"
        config_dest.write_bytes(serialized)

    def _save_timeline_item(self, item: TimelineItem):
        serialized = self._serialize(TimelineItem, item)
        timeline_dest = self.path / "timeline.json"
        json_seq.append(timeline_dest, serialized)

    def _serialize(self, type: type, value: typing.Any):
        adapter = pydantic.TypeAdapter(type)
        json_data = adapter.dump_json(value, indent=2, serialize_as_any=True)
        return json_data


@dataclass(frozen=True, kw_only=True, slots=True)
class TimelineItem:
    type: str = field(init=False, default="unknown")
    timestamp: int = field(init=False, default_factory=lambda: time.time_ns() // 1_000_000)


@dataclass(frozen=True, kw_only=True, slots=True)
class SavedImageAttachment:
    filename: str
    camera_pose: CameraPose | None = None


type ImageAttachment = IImageBitmap | SupportsToImage | SavedImageAttachment


def _save_image_attachments[T: dataclasses_ext.DataclassInstance](
    instance: T, destination: Path, get_image_filename: Callable[[str], str]
) -> T:
    replacements = {}

    fields = dataclasses_ext.fields_with_type_hints(instance)

    for field_name, field_ in fields.items():
        field_type = field_.type

        if field_type == ImageAttachment:
            value = getattr(instance, field_name)
            filename = get_image_filename(field_name)
            new_value = _save_image_attachment(value, destination, filename)
            replacements[field_name] = new_value

        elif field_type == list[ImageAttachment]:
            values = getattr(instance, field_name)
            new_values = []
            for n, value in enumerate(values):
                n_field_name = f"{field_name}-{n:03d}"
                filename = get_image_filename(n_field_name)
                new_value = _save_image_attachment(value, destination, filename)
                new_values.append(new_value)
            replacements[field_name] = new_values

        else:
            continue

    if not replacements:
        return instance

    return dataclasses.replace(instance, **replacements)


def _save_image_attachment(value: ImageAttachment, destination: Path, filename: str):
    camera_pose = None

    match value:
        case SavedImageAttachment():
            return value
        case VisionImage() | Checkpoint():
            camera_pose = value.camera_pose
        case SupportsImageEncoding():
            pass
        case SupportsToImage():
            value = value.to_image()
        case _:
            pass

    image_dest = destination / filename
    value.save(image_dest)

    return SavedImageAttachment(filename=filename, camera_pose=camera_pose)


@dataclass(frozen=True, kw_only=True, slots=True)
class MechanicallyHomed(TimelineItem):
    type: str = field(init=False, default="mechanically_homed")


@dataclass(frozen=True, kw_only=True, slots=True)
class VisuallyHomed(TimelineItem):
    type: str = field(init=False, default="visually_homed")
    starting_position: Vec2
    final_position: Vec2
    total_motion: Vec2
    result_chart: ImageAttachment
    original_images: list[ImageAttachment]

    @classmethod
    def create_from_result(cls, result: VisualSeekResult) -> VisuallyHomed:
        return cls(
            starting_position=result.starting_position,
            final_position=result.final_position,
            total_motion=result.total_motion,
            result_chart=result.create_chart(),
            original_images=list(result.original_images),
        )


@dataclass(frozen=True, kw_only=True, slots=True)
class CalibratedNozzleOffset(TimelineItem):
    type: str = field(init=False, default="calibrated_nozzle_offset")
    nozzle: str
    offset: Vec2
    starting_position: Vec2
    final_position: Vec2
    total_motion: Vec2
    result_chart: ImageAttachment
    original_images: list[ImageAttachment]

    @classmethod
    def create_from_result(cls, result: VisualSeekResult, nozzle: str, offset: Vec2) -> CalibratedNozzleOffset:
        return cls(
            nozzle=nozzle,
            offset=offset,
            starting_position=result.starting_position,
            final_position=result.final_position,
            total_motion=result.total_motion,
            result_chart=result.create_chart(),
            original_images=list(result.original_images),
        )


@dataclass(frozen=True, kw_only=True, slots=True)
class SavedNozzleOffset(TimelineItem):
    type: str = field(init=False, default="saved_nozzle_offset")
    nozzle: str
    offset: Vec2


@dataclass(frozen=True, kw_only=True, slots=True)
class SetFeederPickXYZ(TimelineItem):
    type: str = field(init=False, default="set_feeder_pick_xyz")
    feeder_name: str
    pick_xyz: Vec3


@dataclass(frozen=True, kw_only=True, slots=True)
class MeasuredFiducial(TimelineItem):
    type: str = field(init=False, default="measured_fiducial")
    board_name: str
    fiducial_name: str
    starting_position: Vec2
    final_position: Vec2
    total_motion: Vec2
    result_chart: ImageAttachment
    original_images: list[ImageAttachment]

    @classmethod
    def create_from_result(cls, result: VisualSeekResult, board_name: str, fiducial_name: str) -> MeasuredFiducial:
        return cls(
            board_name=board_name,
            fiducial_name=fiducial_name,
            starting_position=result.starting_position,
            final_position=result.final_position,
            total_motion=result.total_motion,
            result_chart=result.create_chart(),
            original_images=list(result.original_images),
        )


@dataclass(frozen=True, kw_only=True, slots=True)
class ManuallyLocatedFiducial(TimelineItem):
    type: str = field(init=False, default="manually_located_fiducial")
    board_name: str
    fiducial_name: str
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
    part: PartConfig
    board_name: str
    placement_reference: str
    nozzle: str
    part_pose: tuple[Vec2, Angle]

    target_rotation: Angle
    angular_tolerance: Angle
    linear_tolerance: float

    total_linear_motion: Vec2
    total_rotational_motion: Angle
    remaining_linear_motion: Vec2
    remaining_rotational_motion: Angle
    measured_obb: OBBox2
    nozzle_position: Vec2
    nozzle_rotation: Angle

    result_chart: ImageAttachment
    original_images: list[ImageAttachment]

    @classmethod
    def create_from_result(
        cls,
        *,
        result: PartAlignmentResult,
        part: PartConfig,
        board_name: str,
        placement_reference: str,
        nozzle: str,
        part_pose: tuple[Vec2, Angle],
    ) -> VisuallyAlignedPart:
        return cls(
            part=part,
            board_name=board_name,
            placement_reference=placement_reference,
            nozzle=nozzle,
            part_pose=part_pose,
            target_rotation=result.target_rotation,
            angular_tolerance=Angle(degrees=result.angular_tolerance),
            linear_tolerance=result.linear_tolerance,
            total_linear_motion=result.total_linear_motion,
            total_rotational_motion=result.total_rotational_motion,
            remaining_linear_motion=result.remaining_linear_motion,
            remaining_rotational_motion=result.remaining_rotational_motion,
            measured_obb=result.measured_obb,
            nozzle_position=result.nozzle_position,
            nozzle_rotation=result.nozzle_rotation,
            result_chart=result.create_chart(),
            original_images=list(result.original_images),
        )


@dataclass(frozen=True, kw_only=True, slots=True)
class ManuallyAlignedPart(TimelineItem):
    type: str = field(init=False, default="nonvisually_aligned_part")
    part: PartConfig
    board_name: str
    placement_reference: str
    nozzle: str
    part_pose: tuple[Vec2, Angle]
    target_rotation: Angle
    nozzle_position: Vec2
    nozzle_rotation: Angle


@dataclass(frozen=True, kw_only=True, slots=True)
class NonvisuallyAlignedPart(TimelineItem):
    type: str = field(init=False, default="nonvisually_aligned_part")
    part: PartConfig
    board_name: str
    placement_reference: str
    nozzle: str
    part_pose: tuple[Vec2, Angle]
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
