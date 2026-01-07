# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.common import protocol_stub as pstub
from glimmer.dogfood2.app.preflight import (
    bottom_camera,
    feeders,
    fiducial,
    mechanical_home,
    primary_nozzle,
    review,
    secondary_nozzle,
    visual_home,
)


class IMachine(Protocol):
    def for_mechanical_home(self) -> mechanical_home.IMachine: ...
    def for_visual_home(self) -> visual_home.IMachine: ...
    def for_primary_nozzle(self) -> primary_nozzle.IMachine: ...
    def for_bottom_camera(self) -> bottom_camera.IMachine: ...
    def for_secondary_nozzle(self) -> secondary_nozzle.IMachine: ...
    def for_feeders(self) -> feeders.IMachine: ...
    def for_boards(self) -> fiducial.IMachine: ...
    def for_review(self) -> review.IMachine: ...


def create_machine_stub() -> IMachine:
    stub = pstub.create(IMachine)
    pstub.method(stub.for_mechanical_home).return_value = mechanical_home.create_machine_stub()
    pstub.method(stub.for_visual_home).return_value = visual_home.create_machine_stub()
    pstub.method(stub.for_primary_nozzle).return_value = primary_nozzle.create_stub()
    pstub.method(stub.for_bottom_camera).return_value = bottom_camera.create_machine_stub()
    pstub.method(stub.for_secondary_nozzle).return_value = secondary_nozzle.create_machine_stub()
    pstub.method(stub.for_feeders).return_value = feeders.create_machine_stub()
    pstub.method(stub.for_boards).return_value = fiducial.create_machine_stub()
    pstub.method(stub.for_review).return_value = review.create_machine_stub()
    return stub
