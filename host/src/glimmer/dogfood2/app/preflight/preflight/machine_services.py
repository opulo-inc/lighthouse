# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from glimmer.common import protocol_stub as pstub
from glimmer.dogfood2.app.preflight import (
    check_bottom_camera,
    check_feeders,
    check_fiducial,
    check_mechanical_home,
    check_primary_nozzle,
    check_secondary_nozzle,
    check_visual_home,
    review,
)


class IMachineServices(Protocol):
    def for_check_mechanical_home(self) -> check_mechanical_home.IMachineService: ...
    def for_check_visual_home(self) -> check_visual_home.IMachineService: ...
    def for_check_primary_nozzle(self) -> check_primary_nozzle.IMachineService: ...
    def for_check_bottom_camera(self) -> check_bottom_camera.IMachineService: ...
    def for_check_secondary_nozzle(self) -> check_secondary_nozzle.IMachineService: ...
    def for_check_feeders(self) -> check_feeders.IMachineService: ...
    def for_check_boards(self) -> check_fiducial.IMachineService: ...
    def for_review(self) -> review.IMachineService: ...


def create_machine_services_stub() -> IMachineServices:
    stub = pstub.create(IMachineServices)
    pstub.method(stub.for_check_mechanical_home).return_value = check_mechanical_home.create_machine_service_stub()
    pstub.method(stub.for_check_visual_home).return_value = check_visual_home.create_machine_service_stub()
    pstub.method(stub.for_check_primary_nozzle).return_value = check_primary_nozzle.create_machine_service_stub()
    pstub.method(stub.for_check_bottom_camera).return_value = check_bottom_camera.create_machine_service_stub()
    pstub.method(stub.for_check_secondary_nozzle).return_value = check_secondary_nozzle.create_machine_service_stub()
    pstub.method(stub.for_check_feeders).return_value = check_feeders.create_machine_service_stub()
    pstub.method(stub.for_check_boards).return_value = check_fiducial.create_machine_service_stub()
    pstub.method(stub.for_review).return_value = review.create_machine_service_stub()
    return stub
