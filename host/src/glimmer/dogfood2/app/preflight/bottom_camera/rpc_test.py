# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec3
from glimmer.common.result import Err, Ok, is_err, is_ok
from glimmer.dogfood2.app.preflight import measurement
from glimmer.dogfood2.app.preflight.check import Outcome
from glimmer.dogfood2.app.preflight.check_repository import CheckRepositoryStub
from glimmer.vision.image import VisionImage

from . import model
from .machine import IMachine, create_machine_stub
from .rpc import BottomCameraRPC, Check
from .service import Service

INITIAL_POSITION = Vec3(10, 20, 5)
INITIAL_PIXELS_PER_MM = 42


@pytest.fixture
def machine() -> IMachine:
    machine = create_machine_stub()
    pstub.method(machine.get_bottom_camera_position).return_value = INITIAL_POSITION
    pstub.method(machine.get_bottom_camera_pixels_per_mm).return_value = INITIAL_PIXELS_PER_MM
    return machine


@pytest.fixture
def repository() -> CheckRepositoryStub:
    return CheckRepositoryStub(value=model.Check())


@pytest.fixture
def create_service(machine: IMachine, repository: CheckRepositoryStub) -> Callable[[], Service]:
    def factory():
        return Service(machine=machine, repository=repository)

    return factory


@pytest.fixture
def controller(create_service) -> BottomCameraRPC:
    return BottomCameraRPC(create_service=create_service)


def test_get(controller: BottomCameraRPC):
    response = controller.get()
    assert isinstance(response, Check)
    assert response.state == "initial"


def test_basic_flow(controller: BottomCameraRPC, machine: IMachine):
    check = controller.get()
    assert check.state == "initial"

    controller.start()

    check = controller.get()
    assert check.state == "started"

    controller.move_to_initial()

    check = controller.get()
    assert check.state == "moved_to_initial"
    assert check.position == INITIAL_POSITION
    assert check.pixels_per_mm == INITIAL_PIXELS_PER_MM
    assert pstub.method(machine.move_bottom_camera_nozzle).last_call == pstub.call(INITIAL_POSITION), (
        "the last move should have been to the initial position"
    )

    expected_position = Vec3(11, 19, INITIAL_POSITION.z)
    pstub.method(machine.measure_bottom_camera_position).return_value = Ok(
        measurement.XYMeasurement(
            expected_position.xy,
            image=VisionImage.create_empty(),
        )
    )

    controller.measure_position()

    check = controller.get()
    assert check.state == "position_measured"
    assert check.position == expected_position, "position should be updated to the measured position"
    assert is_ok(check.position_result), "should have a successful position result"
    assert pstub.method(machine.move_bottom_camera_nozzle).last_call == pstub.call(expected_position), (
        "the last move should have been to the measured position"
    )
    # TODO: Publish image

    controller.confirm_measured_position()

    check = controller.get()
    assert check.state == "position_confirmed"

    assert pstub.method(machine.confirm_bottom_camera_position).last_call == pstub.call(expected_position), (
        "should have confirmed the measured position on the machine"
    )

    expected_pixels_per_mm = 41
    pstub.method(machine.measure_bottom_camera_pixels_per_mm).return_value = Ok(
        measurement.ScalarMeasurement(
            expected_pixels_per_mm,
            image=VisionImage.create_empty(),
        )
    )

    controller.measure_pixels_per_mm()

    check = controller.get()
    assert check.state == "pixels_per_mm_measured"
    assert check.pixels_per_mm == expected_pixels_per_mm, "pixels_per_mm should be updated to the measured value"
    assert is_ok(check.pixels_per_mm_result), "should have a successful pixels_per_mm result"

    controller.confirm_measured_pixels_per_mm()

    assert pstub.method(machine.confirm_bottom_camera_pixels_per_mm).last_call == pstub.call(expected_pixels_per_mm), (
        "should have set the measured pixels_per_mm on the machine"
    )

    check = controller.get()
    assert check.state == "done"
    assert check.outcome == Outcome.COMPLETED


def test_manual_flow(controller: BottomCameraRPC, machine: IMachine):
    controller.start()
    controller.move_to_initial()

    pstub.method(machine.measure_bottom_camera_position).return_value = Err(
        measurement.Error("measurement failed"),
    )
    pstub.method(machine.measure_bottom_camera_pixels_per_mm).return_value = Err(
        measurement.Error("measurement failed"),
    )

    controller.measure_position()

    check = controller.get()
    assert check.state == "position_errored"
    assert is_err(check.position_result)
    assert check.position == INITIAL_POSITION, "position should remain at the initial position after failed measurement"

    manual_position = Vec3(15, 25, 3)

    controller.adjust_position(position=manual_position)

    check = controller.get()
    assert check.state == "position_modified"
    assert check.position == manual_position, "position should be updated to the manually adjusted position"

    controller.confirm_manual_position()

    assert pstub.method(machine.confirm_bottom_camera_position).last_call == pstub.call(manual_position), (
        "should have confirmed the manually adjusted position on the machine"
    )

    controller.measure_pixels_per_mm()

    check = controller.get()
    assert check.state == "pixels_per_mm_errored"
    assert is_err(check.pixels_per_mm_result)
    assert check.pixels_per_mm == INITIAL_PIXELS_PER_MM, (
        "pixels_per_mm should remain at the initial value after failed measurement"
    )

    controller.confirm_manual_pixels_per_mm()

    assert pstub.method(machine.confirm_bottom_camera_pixels_per_mm).last_call == pstub.call(INITIAL_PIXELS_PER_MM)

    check = controller.get()
    assert check.state == "done"
    assert check.outcome == Outcome.COMPLETED
