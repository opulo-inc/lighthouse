# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.common.geometry.camera_pose import CameraPose
from glimmer.common.geometry.obbox2 import OBBox2
from glimmer.dogfood.app.common.jogger import IRobot, IRobotXYR, TupleXYR
from glimmer.dogfood.app.feeders.photon_feeders import FedPart
from glimmer.dogfood.framework import Ok
from glimmer.pnp.part_alignment import PartAlignmentResult, PartAlignmentStepResult
from glimmer.pnp.placement_pose import PlacementPose
from glimmer.pnp.vision.part_detection import PartDetectionResult
from glimmer.vision.image import VisionImage

from .provider import IPickRobot, IProvider
from .types.placement import AlignResult, DetectionOptions, FeedResult, ManualPartAlignment, PartInfo, PickResult

CAMERA_POSE = CameraPose.create_from_known_properties(image_size=(1, 1), position=(0, 0), pixels_per_mm=10)
IMAGE = VisionImage.create_empty(camera_pose=CAMERA_POSE)
OBB = OBBox2((0, 0), (1, 1), 0)


def create_feed_result(part_info: PartInfo, pick_xyz: Vec3 | None = None) -> FeedResult:
    if pick_xyz is None:
        pick_xyz = Vec3(0, 0, 0)
    return Ok(
        FedPart(
            feeder_name=f"{part_info.name}:feeder",
            part_name=part_info.name,
            nozzle=part_info.nozzle,
            pick_xyz=pick_xyz,
        )
    )


def create_part_detection_result() -> PartDetectionResult:
    detected = PartDetectionResult.create_from_camera_space(image=IMAGE, obb=OBB)
    return detected


def create_align_result(part_info: PartInfo | None = None, pose: PlacementPose | None = None):
    # TODO: It probably makes sense to move this into part_alignment as a helper for tests.
    return Ok(
        PartAlignmentResult(
            steps=[
                PartAlignmentStepResult(
                    image=IMAGE,
                    detected=create_part_detection_result(),
                    target_position=Vec2.zero(),
                    target_rotation=Angle(degrees=0),
                    nozzle_position=Vec2.zero(),
                    nozzle_rotation=Angle(degrees=0),
                    delta_position=Vec2.zero(),
                    delta_rotation=Angle(degrees=0),
                    axis_of_rotation=Vec2.zero(),
                    post_rotation_position=Vec2.zero(),
                    next_nozzle_position=Vec2.zero(),
                    next_nozzle_rotation=Angle(degrees=0),
                )
            ],
            target_rotation=pose.world_rotation if pose is not None else Angle(degrees=0),
            angular_tolerance=0,
            linear_tolerance=0,
        )
    )


def create_manual_align_result():
    return Ok(ManualPartAlignment(offset=Vec2.zero(), rotation=Angle(degrees=0)))


@dataclass
class ProviderStub(IProvider):
    fed_: list[str] = field(init=False, default_factory=list)
    picked_: list[str] = field(init=False, default_factory=list)
    picked_xyz_: list[Vec3] = field(init=False, default_factory=list)
    aligned_: list[str] = field(init=False, default_factory=list)
    aligned_options_: list[DetectionOptions] = field(init=False, default_factory=list)
    aligned_xyr_: list[tuple[Vec2, Angle]] = field(init=False, default_factory=list)
    manually_aligned_: list[str] = field(init=False, default_factory=list)
    placed_: list[str] = field(init=False, default_factory=list)
    placed_xyr_: list[tuple[Vec2, Angle]] = field(init=False, default_factory=list)
    discarded_: list[str] = field(init=False, default_factory=list)
    feed_result_: FeedResult | None = field(init=False, default=None)
    pick_result_: PickResult = field(init=False, default_factory=lambda: Ok(None))
    align_result_: AlignResult = field(init=False, default_factory=lambda: create_align_result())
    manual_align_result_: AlignResult = field(init=False, default_factory=lambda: create_manual_align_result())
    manual_pick_xyz_: dict[str, Vec3] = field(init=False, default_factory=dict)

    @override
    def feed(self, part_info) -> FeedResult:
        self.fed_.append(part_info.name)
        return self.feed_result_ or create_feed_result(part_info)

    @override
    def pick(self, part_info, pick_xyz) -> PickResult:
        self.picked_.append(part_info.name)
        self.picked_xyz_.append(pick_xyz)
        return self.pick_result_

    @override
    def visual_align(self, part_info, pose, detection_options) -> AlignResult:
        self.aligned_.append(part_info.name)
        self.aligned_options_.append(detection_options)
        self.aligned_xyr_.append((pose.world_position, pose.world_rotation))
        return self.align_result_

    @override
    def manual_align(self, part_info, pose) -> AlignResult:
        self.manually_aligned_.append(part_info.name)
        return self.manual_align_result_

    @override
    def place(self, part_info, pose) -> None:
        self.placed_.append(part_info.name)
        self.placed_xyr_.append((pose.world_position, pose.world_rotation))

    @override
    def discard(self, part_info) -> None:
        self.discarded_.append(part_info.name)

    @override
    def create_part_alignment_robot(self, nozzle: str) -> IRobotXYR:
        return PartAlignmentRobotStub(position_=(Vec2.zero(), Angle(degrees=0)))

    @override
    def create_pick_robot(self, nozzle):
        return PickRobotStub(position_=Vec3.zero())

    @override
    def save_pick_xyz(self, feeder_name: str, pick_xyz: Vec3):
        self.manual_pick_xyz_[feeder_name] = pick_xyz


@dataclass(slots=True, kw_only=True)
class PartAlignmentRobotStub(IRobot[TupleXYR]):
    position_: TupleXYR

    @override
    def position(self):
        return self.position_

    @override
    def move(self, position):
        self.position_ = position

    @override
    def move_safe_z(self):
        pass


@dataclass(slots=True, kw_only=True)
class PickRobotStub(IPickRobot):
    position_: Vec3
    vacuum_enabled_: bool = False

    @override
    def position(self):
        return self.position_

    @override
    def move(self, position):
        self.position_ = position

    @override
    def move_safe_z(self):
        pass

    @property
    @override
    def is_vacuum_enabled(self) -> bool:
        return self.vacuum_enabled_

    @override
    def enable_vacuum(self):
        self.vacuum_enabled_ = True

    @override
    def disable_vacuum(self):
        self.vacuum_enabled_ = False
