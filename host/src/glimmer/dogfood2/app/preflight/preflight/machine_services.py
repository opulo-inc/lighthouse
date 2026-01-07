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


class IMachineServices(Protocol):
    def for_check_mechanical_home(self) -> mechanical_home.IMachine: ...
    def for_check_visual_home(self) -> visual_home.IMachine: ...
    def for_check_primary_nozzle(self) -> primary_nozzle.IMachine: ...
    def for_check_bottom_camera(self) -> bottom_camera.IMachineService: ...
    def for_check_secondary_nozzle(self) -> secondary_nozzle.IMachineService: ...
    def for_check_feeders(self) -> feeders.IMachine: ...
    def for_check_boards(self) -> fiducial.IMachineService: ...
    def for_review(self) -> review.IMachine: ...


def create_machine_services_stub() -> IMachineServices:
    stub = pstub.create(IMachineServices)
    pstub.method(stub.for_check_mechanical_home).return_value = mechanical_home.create_machine_stub()
    pstub.method(stub.for_check_visual_home).return_value = visual_home.create_machine_stub()
    pstub.method(stub.for_check_primary_nozzle).return_value = primary_nozzle.create_stub()
    pstub.method(stub.for_check_bottom_camera).return_value = bottom_camera.create_machine_service_stub()
    pstub.method(stub.for_check_secondary_nozzle).return_value = secondary_nozzle.create_machine_service_stub()
    pstub.method(stub.for_check_feeders).return_value = feeders.create_machine_stub()
    pstub.method(stub.for_check_boards).return_value = fiducial.create_machine_service_stub()
    pstub.method(stub.for_review).return_value = review.create_machine_service_stub()
    return stub
