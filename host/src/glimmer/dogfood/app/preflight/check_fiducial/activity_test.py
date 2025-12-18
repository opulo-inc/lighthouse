# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec2, Vec2Like
from glimmer.common.itertools_ext import first
from glimmer.common.result import Err, Ok, is_err, is_ok
from glimmer.dogfood.app.common.image_publisher import IImagePublisher
from glimmer.dogfood.app.job import Fiducial, Job
from glimmer.dogfood.app.preflight.common.measurement import MeasureError, XYMeasurement
from glimmer.dogfood.framework import ApplicationScenario
from glimmer.vision.image import VisionImage

from .activity import CheckFiducialActivity
from .machine_service import IMachineService, create_machine_service_stub
from .service import CheckFiducialService


@pytest.fixture
def fiducial(job: Job) -> Fiducial:
    return first(first(job.boards.values()).fiducials.values())


@pytest.fixture
def machine() -> IMachineService:
    return create_machine_service_stub()


def set_measure_result_ok(machine: IMachineService, position: Vec2Like):
    pstub.method(machine.measure_fiducial_position).return_value = Ok(
        XYMeasurement(
            Vec2(position),
            image=VisionImage.create_empty(),
        )
    )


def set_measure_result_err(machine: IMachineService, message: str):
    pstub.method(machine.measure_fiducial_position).return_value = Err(MeasureError(message=message))


def test_basic_workflow(
    fiducial: Fiducial,
    machine: IMachineService,
    scenario: ApplicationScenario,
    image_publisher: IImagePublisher,
    example_data_path: Path,
):
    # Runs through the typical workflow with a single, successful measurement
    rough_position = fiducial.pose.world_position

    service = CheckFiducialService.create(fiducial, machine=machine, image_publisher=image_publisher)
    activity = scenario.launch(CheckFiducialActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.state == "prepared", "should start with prepared"
    assert state.is_optional is False, "should be required"

    set_measure_result_ok(machine, (42, 24))

    activity.actions.measure()

    state = activity.state()
    assert state.state == "measured", "should have successfully measured"
    assert state.position == (42, 24), "should be set to the result's position"
    assert state.initial_position == rough_position, "should be the initial position"
    assert is_ok(state.result), "should be ok"
    assert state.result_image_url is not None, "should have published the result image"

    activity.actions.confirm_measured()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert state.was_manual is False, "should not be manual"

    assert activity.is_current is False, "should have popped itself off the stack"

    assert fiducial.is_position_confirmed is True, "should have confirmed the fiducial"
    assert fiducial.confirmed_position == (42, 24), "should have set the confirmed position"

    # Save example data
    for state in activity.recorder().unique_timeline_of(lambda s: s.state):
        scenario.encode_and_save(state, example_data_path / f"{state.state}.json")


def test_measure_fail_and_manual(
    fiducial: Fiducial,
    machine: IMachineService,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    service = CheckFiducialService.create(fiducial, machine=machine)
    activity = scenario.launch(CheckFiducialActivity(service=service), enable_recorder=True)

    set_measure_result_err(machine, "oh no")

    activity.actions.measure()

    state = activity.state()
    assert state.state == "failed"
    assert is_err(state.result), "should be an error"
    activity.save_encoded_state(example_data_path / f"{state.state}.json")

    activity.actions.adjust_position(position=(20, 40))
    activity.actions.confirm_manual()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert state.position == (20, 40), "should be set to the manual position"
    assert state.was_manual is True, "should be marked manual"
    activity.save_encoded_state(example_data_path / f"{state.state}_manual.json")

    assert fiducial.is_position_confirmed is True, "should have confirmed the fiducial"
    assert fiducial.confirmed_position == (20, 40), "should have set the confirmed position"


@pytest.fixture
def confirmed_fiducial(fiducial: Fiducial) -> Fiducial:
    fiducial.confirmed_position = fiducial.pose.world_position
    fiducial.is_position_confirmed = True
    return fiducial


def test_optional_skip(
    confirmed_fiducial: Fiducial,
    machine: IMachineService,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    service = CheckFiducialService.create(confirmed_fiducial, machine=machine)
    activity = scenario.launch(CheckFiducialActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.state == "prepared", "should start at prepared when optional"
    assert state.is_optional is True, "should be optional"
    activity.save_encoded_state(example_data_path / f"{state.state}_optional.json")

    activity.actions.skip()

    state = activity.state()
    assert state.state == "done", "should be done after skip()"
    assert state.was_skipped is True


def test_cancel(
    confirmed_fiducial: Fiducial,
    machine: IMachineService,
    scenario: ApplicationScenario,
):
    service = CheckFiducialService.create(confirmed_fiducial, machine=machine)
    activity = scenario.launch(CheckFiducialActivity(service=service), enable_recorder=True)

    activity.actions.cancel()

    assert activity.state().was_cancelled is True
    assert scenario.state.current_activity is None
