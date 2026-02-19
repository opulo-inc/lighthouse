# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Final

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.common.result import Err, Ok
from glimmer.dogfood.app import feeders, job
from glimmer.vision.image import VisionImage

from .machine import IMachine
from .models import (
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

FED_PART: Final = feeders.FedPart(
    feeder_type="photon",
    feeder_name="photon:1",
    part_name="stub",
    pick_position=Vec3(1, 2, 3),
)
FEED_OK: Final = Ok(FED_PART)

PICKED_PART: Final = PickedPart(
    by=PickedBy.MACHINE,
    position=Vec3(1, 2, 3),
)
PICK_OK: Final = Ok(PICKED_PART)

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

    def __post_init__(self):
        stub = self.machine = pstub.create(IMachine)
        pstub.method(stub.feeder_name_for_part).return_value = FED_PART.feeder_name
        pstub.method(stub.feed).return_value = FEED_OK
        pstub.method(stub.pick).return_value = PICK_OK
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

    def match_part(self, name: str, criterion: bool | Placement | job.Part | str) -> bool:  # noqa: FBT001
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

    def feed_stub(self, part: job.Part):
        if self.match_part(part.name, self.err_on_feed):
            return Err(feeders.FeederError(f"simulated feeder error for part {part.name}"))
        return FEED_OK

    def pick_stub(self, part: job.Part, pick_position: Vec3):
        if self.match_part(part.name, self.err_on_pick):
            return Err(PickError(message=f"simulated pick error for part {part.name}"))
        return Ok(
            replace(
                PICKED_PART,
                position=pick_position,
            )
        )

    def align_stub(self, target: TargetPartPose, detection_options: DetectionOptions) -> MachineAlignResult:
        if self.match_part(target.part_name, self.err_on_align):
            return Err(
                MachineAlignError(
                    pose=self.get_part_pose_stub(target),
                    message=f"simulated align error for part {target.part_name}",
                    image=EMPTY_IMAGE,
                )
            )

        return Ok(
            MachineAlignedPart(
                pose=self.get_part_pose_stub(target),
                detection_options=detection_options,
                image=EMPTY_IMAGE,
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
        return self.get_part_pose_stub(target).with_position_and_rotation(
            head_position=HEAD_POSITION + offset,
            nozzle_position=REFERENCE_POSITION + offset,
            nozzle_rotation=rotation,
        )
