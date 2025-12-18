# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec2
from glimmer.common.result import Err, Ok, is_err, is_ok
from glimmer.dogfood.app.common.image_publisher import IImagePublisher
from glimmer.dogfood.app.preflight.common.measurement import MeasureError, XYMeasurement
from glimmer.dogfood.framework import ApplicationScenario
from glimmer.vision.image import VisionImage

from .activity import CheckVisualHomeActivity
from .machine_service import IMachineService, create_machine_service_stub
from .service import CheckVisualHomeService


@pytest.fixture
def machine() -> IMachineService:
    return create_machine_service_stub()


def test_basic_workflow(
    machine: IMachineService,
    scenario: ApplicationScenario,
    image_publisher: IImagePublisher,
    example_data_path: Path,
):
    # Runs through the typical workflow where visual home is required and just requires a single, successful measurement
    # to finish
    service = CheckVisualHomeService(machine=machine, image_publisher=image_publisher)
    activity = scenario.launch(CheckVisualHomeActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.state == "prepared", "should have prepared"
    assert state.is_optional is False, "should be required"

    pstub.method(machine.measure_visual_home_position).return_value = Ok(
        XYMeasurement(
            Vec2(42, 24),
            image=VisionImage.create_empty(),
        )
    )

    activity.actions.measure()

    state = activity.state()
    assert state.state == "measured", "should have successfully measured"
    assert state.position == (42, 24), "should be set to the result's position"
    assert state.initial_position == (0, 0), "should be the initial position"
    assert is_ok(state.result), "should be ok"
    assert state.result_image_url is not None, "should have published the result image"

    activity.actions.confirm_measured()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert state.was_manual is False, "should not be manual"

    assert activity.is_current is False, "should have popped itself off the stack"

    assert pstub.method(machine.confirm_visual_home_position).last_call == pstub.call((42, 24)), (
        "should have saved the offset back to the machine"
    )

    # Save example data
    for state in activity.recorder().unique_timeline_of(lambda s: s.state):
        scenario.encode_and_save(state, example_data_path / f"{state.state}.json")


@pytest.fixture
def homed_machine(machine: IMachineService) -> IMachineService:
    pstub.method(machine.is_visually_homed).return_value = True
    pstub.method(machine.get_visual_home_position).return_value = Vec2(42, 62)
    return machine


def test_optional_skip(
    homed_machine: IMachineService,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    service = CheckVisualHomeService(machine=homed_machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    state = activity.state()
    assert state.state == "prepared", "should have prepared"
    assert state.is_optional is True, "should be optional"
    assert state.position == (42, 62), "should be set to the rough position"
    activity.save_encoded_state(example_data_path / "prepared_optional.json")

    activity.actions.skip()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert state.was_skipped is True, "should be marked as skipped"
    assert state.was_manual is False, "should not be marked as manual"
    activity.save_encoded_state(example_data_path / "skipped.json")

    assert activity.is_current is False, "should have popped itself off the stack"


def test_optional_recheck(
    homed_machine: IMachineService,
    scenario: ApplicationScenario,
):
    service = CheckVisualHomeService(machine=homed_machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    state = activity.state()
    assert state.state == "prepared", "should have prepared"
    assert state.is_optional is True, "should be optional"
    assert state.position == (42, 62), "should be set to the rough position"

    pstub.method(homed_machine.measure_visual_home_position).return_value = Ok(XYMeasurement(value=Vec2(42, 24)))

    activity.actions.measure()

    state = activity.state()
    assert state.state == "measured", "should have successfully measured"
    assert state.position == (42, 24), "should be set to the result's position"
    assert state.initial_position == (42, 62), "should be the initial position"
    assert state.is_optional is False, "should no longer be optional"


def test_measure_fail_and_retry(
    machine: IMachineService,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    pstub.method(machine.measure_visual_home_position).return_value = Err(MeasureError(message="oh no"))

    activity.actions.measure()

    state = activity.state()
    assert state.state == "errored", "should be set to errored"
    assert is_err(state.result), "should be an error"
    assert state.result.error.message == "oh no"
    activity.save_encoded_state(example_data_path / "errored.json")

    assert pstub.method(machine.measure_visual_home_position).last_call == pstub.call(
        starting_position=machine.get_visual_home_position(), options=pstub.ANY
    ), "should have measured at the rough visual home position"

    pstub.method(machine.measure_visual_home_position).return_value = Ok(XYMeasurement(value=Vec2(42, 24)))

    activity.actions.measure()

    state = activity.state()
    assert state.state == "measured", "should be measured now that it succeeded"
    assert state.position == (42, 24), "should be the result's position"
    assert is_ok(state.result), "should be ok"


def test_measure_fail_and_manual(
    machine: IMachineService,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    pstub.method(machine.measure_visual_home_position).return_value = Err(MeasureError(message="oh no"))

    activity.actions.measure()

    state = activity.state()
    assert state.state == "errored", "should be errored"
    assert is_err(state.result), "should be an error"

    activity.actions.adjust_position(position=(20, 40))
    activity.actions.confirm_manual()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert state.position == (20, 40), "should be set to the manual position"
    assert state.was_manual is True, "should be marked manual"
    activity.save_encoded_state(example_data_path / "confirmed_manual.json")


def test_position_behavior(
    machine: IMachineService,
    scenario: ApplicationScenario,
):
    pstub.method(machine.get_visual_home_position).return_value = Vec2(42, 24)

    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    pstub.method(machine.measure_visual_home_position).return_value = Err(MeasureError(message="oh no"))

    activity.actions.measure()

    state = activity.state()
    assert state.state == "errored", "should be errored"
    assert is_err(state.result), "should be an error"
    assert state.position == state.initial_position, "should have moved back to the initial position"

    assert pstub.method(machine.move_head_uncalibrated).last_call == pstub.call(state.initial_position), (
        "should have moved back to the initial position"
    )

    activity.actions.adjust_position(position=(20, 40))

    assert activity.state().position == (20, 40), "should have moved to the adjusted position"
    assert pstub.method(machine.move_head_uncalibrated).last_call == pstub.call(Vec2(20, 40)), (
        "should have moved to the adjusted position"
    )

    activity.actions.measure()
    assert activity.state().position == (20, 40), "should have returned to the adjusted position"
    assert pstub.method(machine.move_head_uncalibrated).last_call == pstub.call(Vec2(20, 40)), (
        "should have returned to the adjusted position"
    )

    pstub.method(machine.measure_visual_home_position).return_value = Ok(XYMeasurement(value=Vec2(22, 44)))

    activity.actions.measure()

    assert activity.state().position == (22, 44), "should have moved to the measured position"
    assert pstub.method(machine.move_head_uncalibrated).last_call == pstub.call(Vec2(22, 44)), (
        "should have moved to the measured position"
    )


def test_cancel(
    machine: IMachineService,
    scenario: ApplicationScenario,
):
    service = CheckVisualHomeService(machine=machine)
    activity = scenario.launch(CheckVisualHomeActivity(service=service))

    activity.actions.cancel()

    assert activity.state().was_cancelled is True
    assert scenario.state.current_activity is None
