# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec3
from glimmer.common.geometry.vec2 import Vec2, Vec2Like
from glimmer.common.result import Err, Ok
from glimmer.dogfood.app.common.image_publisher import IImagePublisher
from glimmer.dogfood.app.preflight.common.measurement import MeasureError, ScalarMeasurement, XYMeasurement
from glimmer.dogfood.framework import ApplicationScenario
from glimmer.vision.image import VisionImage

from .activity import CheckBottomCameraActivity
from .machine_service import IMachineService, create_machine_service_stub
from .service import CheckBottomCameraService


@pytest.fixture
def machine() -> IMachineService:
    machine = create_machine_service_stub()
    pstub.method(machine.get_bottom_camera_position).return_value = Vec3(10, 20, 5)
    pstub.method(machine.get_bottom_camera_pixels_per_mm).return_value = 42
    return machine


def set_measure_position_result_ok(machine: IMachineService, value: Vec2Like):
    pstub.method(machine.measure_bottom_camera_position).return_value = Ok(
        XYMeasurement(
            Vec2(value),
            image=VisionImage.create_empty(),
        )
    )


def set_measure_position_result_err(machine: IMachineService, message: str):
    pstub.method(machine.measure_bottom_camera_position).return_value = Err(MeasureError(message=message))


def set_measure_pixels_per_mm_result_ok(machine: IMachineService, value: float):
    pstub.method(machine.measure_bottom_camera_pixels_per_mm).return_value = Ok(
        ScalarMeasurement(
            value,
            image=VisionImage.create_empty(),
        )
    )


def set_measure_pixels_per_mm_result_err(machine: IMachineService, message: str):
    pstub.method(machine.measure_bottom_camera_pixels_per_mm).return_value = Err(MeasureError(message=message))


def test_basic_workflow(
    machine: IMachineService,
    scenario: ApplicationScenario,
    image_publisher: IImagePublisher,
    example_data_path: Path,
):
    service = CheckBottomCameraService(machine=machine, image_publisher=image_publisher)
    activity = scenario.launch(CheckBottomCameraActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.state == "prepared", "should have prepared"
    assert state.position == (10, 20, 5), "should be set to the initial position"
    assert state.pixels_per_mm == 42, "should be set to the initial pixels/mm"

    set_measure_position_result_ok(machine, (11, 19))

    activity.actions.measure_position()

    state = activity.state()
    assert state.state == "position_measured", "should have successfully measured the position"
    assert state.position == (11, 19, 5), "should have updated position based on the result"
    assert state.position_result_image_url is not None, "should have published the result image"

    assert pstub.method(machine.measure_bottom_camera_position).last_call == pstub.call(
        starting_position=Vec2(10, 20),
        options=pstub.ANY,
    ), "should have measured at the initial position"
    assert pstub.method(machine.move_bottom_camera_nozzle).last_call == pstub.call(Vec3(11, 19, 5)), (
        "should have moved to the final measurement position"
    )

    set_measure_pixels_per_mm_result_ok(machine, 41)

    activity.actions.confirm_measured_position()

    assert pstub.method(machine.confirm_bottom_camera_position).last_call == pstub.call((11, 19, 5)), (
        "should have saved the position to the machine"
    )

    state = activity.state()
    assert state.state == "pixels_per_mm_measured", "should have successfully measured pixels/mm"
    assert state.pixels_per_mm == 41, "should have set pixels/mm from result"
    assert state.position == (11, 19, 5), "should not have modified position"
    assert state.pixels_per_mm_result_image_url is not None, "should have published the result image"

    activity.actions.confirm_measured_pixels_per_mm()

    assert pstub.method(machine.confirm_bottom_camera_pixels_per_mm).last_call == pstub.call(41), (
        "should have saved the pixels/mm to the machine"
    )

    state = activity.state()
    assert state.state == "done", "should be done"

    # Save example data
    for state in activity.recorder().unique_timeline_of(lambda s: s.state):
        scenario.encode_and_save(state, example_data_path / f"{state.state}.json")


def test_manual_workflow(machine: IMachineService, scenario: ApplicationScenario, example_data_path: Path):
    set_measure_position_result_err(machine, "naur")
    set_measure_pixels_per_mm_result_err(machine, "nope")

    service = CheckBottomCameraService(machine=machine)
    activity = scenario.launch(CheckBottomCameraActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.state == "prepared", "should have prepared"

    activity.actions.measure_position()

    state = activity.state()
    assert state.state == "position_failed", "should be failed"
    assert state.position == machine.get_bottom_camera_position(), "should be at the initial position"
    scenario.encode_and_save(state, example_data_path / f"{state.state}.json")

    manual_position = machine.get_bottom_camera_position() + Vec3(1, 2, 0)
    activity.actions.adjust_position(manual_position)

    state = activity.state()
    assert state.state == "position_modified", "should be modified since the position was changed"
    assert state.position == manual_position, "should be at the new position"
    assert pstub.method(machine.confirm_bottom_camera_position).call_count == 0, (
        "should not have updated the machine position yet"
    )
    scenario.encode_and_save(state, example_data_path / f"{state.state}.json")

    activity.actions.confirm_manual_position()

    assert pstub.method(machine.confirm_bottom_camera_position).last_call == pstub.call(manual_position), (
        "should have updated the machine position"
    )

    state = activity.state()
    assert state.state == "pixels_per_mm_failed", "should have tried to measure pixels/mm and failed"
    assert pstub.method(machine.confirm_bottom_camera_pixels_per_mm).call_count == 0, (
        "should still be the initial pixels/mm"
    )
    scenario.encode_and_save(state, example_data_path / f"{state.state}.json")

    activity.actions.confirm_manual_pixels_per_mm()

    state = activity.state()
    assert state.state == "done", "should be done"


def test_cancel(machine: IMachineService, scenario: ApplicationScenario):
    service = CheckBottomCameraService(machine=machine)
    activity = scenario.launch(CheckBottomCameraActivity(service=service), enable_recorder=True)

    activity.actions.cancel()

    assert activity.state().was_cancelled is True
    assert scenario.state.current_activity is None
