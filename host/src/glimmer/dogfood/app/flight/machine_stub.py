# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import Final

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Angle, Vec3
from glimmer.common.result import Err, Ok
from glimmer.dogfood.app import feeders, job
from glimmer.vision.image import VisionImage

from .machine import IMachine
from .models import (
    AlignedBy,
    AlignedPart,
    AlignError,
    PickedBy,
    PickedPart,
    PickError,
    Placement,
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
ALIGNED_PART: Final = AlignedPart(
    by=AlignedBy.MACHINE,
    nozzle="left",
    reference=Vec3.zero(),
    position=Vec3(1, 2, 0),
    rotation=Angle(degrees=45),
    image=EMPTY_IMAGE,
)
ALIGN_OK = Ok(ALIGNED_PART)

OPERATOR_ALIGNED_PART: Final = replace(
    ALIGNED_PART,
    by=AlignedBy.OPERATOR,
)


def create() -> IMachine:
    stub = pstub.create(IMachine)
    pstub.method(stub.feeder_name_for_part).return_value = FED_PART.feeder_name
    pstub.method(stub.feed).return_value = FEED_OK
    pstub.method(stub.pick).return_value = PICK_OK
    pstub.method(stub.move_nozzle).return_value = None
    pstub.method(stub.set_vacuum_enabled).return_value = None
    pstub.method(stub.clear_pick).return_value = None
    pstub.method(stub.visual_align).return_value = ALIGN_OK
    pstub.method(stub.start_operator_align).return_value = OPERATOR_ALIGNED_PART
    pstub.method(stub.move_part).side_effect = lambda part, position, rotation: AlignedPart(
        by=AlignedBy.OPERATOR,
        nozzle="left",
        reference=Vec3.zero(),
        position=Vec3(position, 0),
        rotation=rotation,
    )
    pstub.method(stub.place).return_value = None
    pstub.method(stub.place).return_value = None
    pstub.method(stub.discard).return_value = None
    return stub


@dataclass
class MachineStubber:
    err_on_feed: bool | Placement | job.Part | str = False
    err_on_pick: bool | Placement | job.Part | str = False
    err_on_align: bool | Placement | job.Part | str = False

    machine: IMachine = field(default_factory=create, init=False)

    def __post_init__(self):
        pstub.method(self.machine.feed).side_effect = self.feed_stub
        pstub.method(self.machine.pick).side_effect = self.pick_stub
        pstub.method(self.machine.visual_align).side_effect = self.align_stub

    def match_part(self, part: job.Part, criterion: bool | Placement | job.Part | str) -> bool:  # noqa: FBT001
        match criterion:
            case True | False:
                return criterion
            case Placement() as placement:
                return placement.part.name == part.name
            case job.Part() as p:
                return p.name == part.name
            case str() as name:
                return name == part.name
        return False

    def feed_stub(self, part: job.Part):
        if self.match_part(part, self.err_on_feed):
            return Err(feeders.FeederError(f"simulated feeder error for part {part.name}"))
        return FEED_OK

    def pick_stub(self, part: job.Part, pick_position: Vec3):
        if self.match_part(part, self.err_on_pick):
            return Err(PickError(message=f"simulated pick error for part {part.name}"))
        return Ok(
            replace(
                PICKED_PART,
                position=pick_position,
            )
        )

    def align_stub(self, part: job.Part, pose, detection_options):
        if self.match_part(part, self.err_on_align):
            return Err(
                AlignError(
                    message=f"simulated align error for part {part.name}",
                    image=EMPTY_IMAGE,
                )
            )
        return Ok(
            replace(
                ALIGNED_PART,
                nozzle=part.nozzle,
                detection_options=detection_options,
            )
        )
