# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.common.result import Err, Ok
from glimmer.dogfood.app import feeders, job
from glimmer.vision.image import VisionImage

from .machine import IMachine
from .model import (
    DetectionOptions,
    MachineAlignedPart,
    MachineAlignError,
    MachineAlignResult,
    PartPose,
    PickedBy,
    PickedPart,
    PickError,
    Placement,
    TargetPartPose,
)

EMPTY_IMAGE = VisionImage.create_empty()
REFERENCE_POSITION = Vec3(10, 20, 0)
NOZZLE_OFFSET = Vec3(-5, -5, 0)
HEAD_POSITION = (REFERENCE_POSITION + NOZZLE_OFFSET).xy


@dataclass(kw_only=True, slots=True, repr=False)
class MachineStubber:
    err_on_feed: bool | Placement | job.Part | str = False
    err_on_pick: bool | Placement | job.Part | str = False
    err_on_align: bool | Placement | job.Part | str = False

    machine: IMachine = field(init=False)
    last_picked_part: str | None = field(init=False, default=None)

    def __post_init__(self):
        stub = self.machine = pstub.create(IMachine)
        pstub.method(stub.move_nozzle).return_value = None
        pstub.method(stub.set_vacuum_enabled).return_value = None
        pstub.method(stub.clear_pick).return_value = None
        pstub.method(stub.feed).side_effect = self.feed_stub
        pstub.method(stub.pick).side_effect = self.pick_stub
        pstub.method(stub.align).side_effect = self.align_stub
        pstub.method(stub.get_part_pose).side_effect = self.get_part_pose_stub
        pstub.method(stub.adjust_part_pose).side_effect = self.pose_part_stub
        pstub.method(stub.place).return_value = None
        pstub.method(stub.discard).return_value = None
        pstub.method(stub.park).return_value = None

    def match_part(self, name: str | None, criterion: bool | Placement | job.Part | str) -> bool:  # noqa: FBT001
        match criterion:
            case True | False:
                return criterion
            case Placement() as placement:
                return name == placement.part.name
            case job.Part() as p:
                return name == p.name
            case str() as expected_name:
                return name == expected_name
        return False

    def feed_stub(self, feeder: job.Feeder):
        if self.match_part(feeder.part, self.err_on_feed):
            return Err(feeders.FeederError(f"simulated feeder error for {feeder.name!r} with part {feeder.part!r}"))
        return Ok(
            feeders.FeedInfo(
                feeder_type=feeder.type,
                feeder_name=feeder.name,
                part=feeder.part or "unknown",
                nozzle=feeder.nozzle,
                pick_position=feeder.pick_position or Vec3(0, 0, 0),
                initial_rotation=feeder.initial_part_rotation,
            )
        )

    def pick_stub(self, feed_info: feeders.FeedInfo):
        self.last_picked_part = feed_info.part

        if self.match_part(feed_info.part, self.err_on_pick):
            return Err(PickError(message="simulated pick error"))

        return Ok(
            PickedPart(
                by=PickedBy.MACHINE,
                position=feed_info.pick_position,
            ),
        )

    def align_stub(self, target: TargetPartPose, detection_options: DetectionOptions) -> MachineAlignResult:
        if self.match_part(self.last_picked_part, self.err_on_align):
            return Err(
                MachineAlignError(
                    pose=self.get_part_pose_stub(target),
                    message="simulated align error",
                    original_image=EMPTY_IMAGE,
                )
            )

        return Ok(
            MachineAlignedPart(
                pose=self.get_part_pose_stub(target),
                detection_options=detection_options,
                annotated_image=EMPTY_IMAGE,
            )
        )

    def get_part_pose_stub(self, target: TargetPartPose) -> PartPose:
        return PartPose(
            target=target,
            reference_position=REFERENCE_POSITION,
            head_position=HEAD_POSITION,
            nozzle_position=REFERENCE_POSITION,
            nozzle_rotation=target.estimated_nozzle_rotation,
        )

    def pose_part_stub(self, target: TargetPartPose, offset: Vec2, rotation: Angle):
        return self.get_part_pose_stub(target).with_offset_and_rotation(
            offset,
            rotation,
        )
