# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec3
from glimmer.common.geometry.angle import Angle
from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.result import Ok
from glimmer.dogfood.app import feeders, job
from glimmer.dogfood.app.flight.models.placement import PickedBy, PickedPart
from glimmer.pnp.placement_pose import PlacementPose

from .models import AlignedBy, AlignedPart, AlignResult, DetectionOptions, PickResult


class IMachine(Protocol):
    def feeder_name_for_part(self, part_info: job.Part) -> str: ...

    def feed(
        self,
        part: job.Part,
    ) -> feeders.FeedResult: ...

    def pick(
        self,
        part: job.Part,
        pick_position: Vec3,
    ) -> PickResult: ...

    def clear_pick(
        self,
        part: job.Part,
    ) -> None: ...

    def move_nozzle(
        self,
        nozzle: str,
        position: Vec3,
    ): ...

    def set_vacuum_enabled(
        self,
        nozzle: str,
        *,
        enabled: bool,
    ) -> None: ...

    def visual_align(
        self,
        part: job.Part,
        pose: PlacementPose,
        detection_options: DetectionOptions,
    ) -> AlignResult: ...

    # TODO: This needs to be named better. It's capturing the current part alignment as-is.
    def start_operator_align(
        self,
        part: job.Part,
    ) -> AlignedPart: ...

    def move_part(
        self,
        part: job.Part,
        position: Vec2,
        rotation: Angle,
    ) -> AlignedPart: ...

    def place(
        self,
        part: job.Part,
        aligned: AlignedPart,
        pose: PlacementPose,
    ) -> None: ...

    def discard(
        self,
        part: job.Part,
    ) -> None: ...


def create_machine_stub() -> IMachine:
    stub = pstub.create(IMachine)
    pstub.method(stub.feeder_name_for_part).return_value = "photon:1"
    pstub.method(stub.feed).return_value = Ok(
        feeders.FedPart(
            feeder_type="photon",
            feeder_name="photon:1",
            part_name="stub",
            pick_position=Vec3(1, 2, 3),
        )
    )
    pstub.method(stub.pick).return_value = Ok(
        PickedPart(
            by=PickedBy.MACHINE,
            position=Vec3(1, 2, 3),
        )
    )
    pstub.method(stub.move_nozzle).return_value = None
    pstub.method(stub.set_vacuum_enabled).return_value = None
    pstub.method(stub.clear_pick).return_value = None
    pstub.method(stub.visual_align).return_value = Ok(
        AlignedPart(
            by=AlignedBy.MACHINE,
            nozzle="left",
            reference=Vec3.zero(),
            position=Vec3(1, 2, 0),
            rotation=Angle(degrees=45),
        )
    )
    pstub.method(stub.start_operator_align).return_value = AlignedPart(
        by=AlignedBy.OPERATOR,
        nozzle="left",
        reference=Vec3.zero(),
        position=Vec3(1, 2, 0),
        rotation=Angle(degrees=0),
    )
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
