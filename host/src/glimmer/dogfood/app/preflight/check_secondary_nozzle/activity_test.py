# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.result import Err, Ok, is_err, is_ok
from glimmer.dogfood.app.common.image_publisher import IImagePublisher
from glimmer.dogfood.app.preflight.common.measurement import MeasureError, XYMeasurement
from glimmer.dogfood.framework import ApplicationScenario
from glimmer.vision.image import VisionImage

from .activity import CheckSecondaryNozzleActivity
from .machine_service import IMachineService, create_machine_service_stub
from .service import CheckSecondaryNozzleService


@pytest.fixture
def machine() -> IMachineService:
    machine = create_machine_service_stub()
    pstub.method(machine.get_secondary_nozzle_reference_position).return_value = Vec3(10, 20, 5)
    pstub.method(machine.get_secondary_nozzle_offset).return_value = Vec3(1, -1, 0)
    pstub.method(machine.measure_secondary_nozzle_position).return_value = Ok(
        XYMeasurement(
            Vec2(9, 21),
            image=VisionImage.create_empty(),
        )
    )
    return machine


def test_basic_workflow(
    machine: IMachineService,
    scenario: ApplicationScenario,
    image_publisher: IImagePublisher,
    example_data_path: Path,
):
    service = CheckSecondaryNozzleService(machine=machine, image_publisher=image_publisher)
    activity = scenario.launch(CheckSecondaryNozzleActivity(service=service), enable_recorder=True)

    state = activity.state()
    assert state.state == "prepared", "should be prepared"
    assert state.name == "secondary"
    assert state.reference_position == (10, 20, 5)
    assert state.initial_offset == (1, -1, 0)
    assert state.offset == (1, -1, 0)

    activity.actions.measure()

    state = activity.state()
    assert state.state == "measured", "should have successfully measured"
    assert state.position == (9, 21, 5), "should have moved over the the measure position"
    assert state.offset == (1, -1, 0), "should still be the same offset"
    assert is_ok(state.result), "should be ok"
    assert state.result_image_url is not None, "should have published the result image"

    activity.actions.confirm_measured()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert state.was_manual is False, "should not be manual"

    assert activity.is_current is False, "should have popped itself off the stack"

    assert pstub.method(machine.confirm_secondary_nozzle_offset).last_call == pstub.call((1, -1, 0)), (
        "should have set the offset back to the machine"
    )

    # Save example data
    for state in activity.recorder().unique_timeline_of(lambda s: s.state):
        scenario.encode_and_save(state, example_data_path / f"{state.state}.json")


def test_measure_fail_and_manual(
    machine: IMachineService,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    service = CheckSecondaryNozzleService(machine=machine)
    activity = scenario.launch(CheckSecondaryNozzleActivity(service=service))

    pstub.method(machine.measure_secondary_nozzle_position).return_value = Err(MeasureError("oh no"))

    activity.actions.measure()

    state = activity.state()
    assert state.state == "failed", "should be set to failed"
    assert is_err(state.result), "should be an error"
    assert state.position == (9, 21, 5), "should still be over the the measure position"
    scenario.encode_and_save(state, example_data_path / f"{state.state}.json")

    activity.actions.adjust_position(position=(10, 20))
    activity.actions.confirm_manual()

    state = activity.state()
    assert state.state == "done", "should be done"
    assert state.position == (10, 20, 5), "should be set to the manual position"
    assert state.offset == (0, 0, 0), "should have recalculated the offset"
    assert state.was_manual is True, "should be marked manual"

    assert activity.is_current is False, "should have popped itself off the stack"

    assert pstub.method(machine.confirm_secondary_nozzle_offset).last_call == pstub.call((0, 0, 0)), (
        "should have set the offset back to the machine"
    )


def test_cancel(
    machine: IMachineService,
    scenario: ApplicationScenario,
):
    service = CheckSecondaryNozzleService(machine=machine)
    activity = scenario.launch(CheckSecondaryNozzleActivity(service=service))

    activity.actions.cancel()

    assert activity.state().was_cancelled is True
    assert scenario.state.current_activity is None
