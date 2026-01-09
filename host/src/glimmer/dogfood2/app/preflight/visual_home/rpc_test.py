# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.result import Err, Ok, is_ok
from glimmer.dogfood2.app.preflight import measurement
from glimmer.dogfood2.app.preflight.check import Outcome
from glimmer.dogfood2.app.preflight.check_repository import CheckRepositoryStub
from glimmer.vision.image import VisionImage

from . import model
from .machine import IMachine, create_machine_stub
from .rpc import Check, VisualHomeRPC
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def repository() -> CheckRepositoryStub:
    return CheckRepositoryStub(value=model.Check())


@pytest.fixture
def create_service(machine: IMachine, repository: CheckRepositoryStub) -> Callable[[], Service]:
    def factory():
        return Service(machine=machine, repository=repository)

    return factory


@pytest.fixture
def controller(create_service) -> VisualHomeRPC:
    return VisualHomeRPC(create_service=create_service)


def test_get(controller: VisualHomeRPC):
    response = controller.get()
    assert isinstance(response, Check)
    assert response.state == "initial"


def test_basic_flow(controller: VisualHomeRPC, machine: IMachine):
    # Runs through the typical workflow where visual home is required and just requires a single, successful measurement
    # to finish

    check = controller.get()
    assert check.state == "initial"

    controller.start()

    check = controller.get()
    assert check.state == "started"
    assert check.is_optional is False, "should be required"

    pstub.method(machine.measure_visual_home_position).return_value = Ok(
        measurement.XYMeasurement(
            Vec2(42, 24),
            image=VisionImage.create_empty(),
        )
    )

    controller.measure()

    check = controller.get()
    assert check.state == "measured", "should have successfully measured"
    assert check.position == (42, 24), "should have the measured position"
    assert check.initial_position == (0, 0)
    assert is_ok(check.result), "should have a successful result"

    # TODO: publish image!

    controller.confirm_measured()

    check = controller.get()
    assert check.state == "done", "should be done after confirming measured"
    assert check.was_manual is False
    assert check.is_done is True
    assert check.outcome == Outcome.COMPLETED


@pytest.fixture
def homed_machine(machine: IMachine) -> IMachine:
    pstub.method(machine.is_visually_homed).return_value = True
    return machine


def test_optional_skip_flow(controller: VisualHomeRPC, homed_machine: IMachine):
    # Tests the flow where the machine has already been visually homed before, so the check is optional and can be skipped
    controller.start()

    check = controller.get()
    assert check.state == "started"
    assert check.is_optional is True, "should be optional"

    controller.skip()

    check = controller.get()
    assert check.state == "done"
    assert check.outcome == Outcome.SKIPPED


def test_optional_recheck_flow(controller: VisualHomeRPC, homed_machine: IMachine):
    # Tests the flow where the machine has already been visually homed before, but the user wants to re-check it
    controller.start()

    check = controller.get()
    assert check.state == "started"
    assert check.is_optional is True, "should be optional"

    pstub.method(homed_machine.measure_visual_home_position).return_value = Ok(
        measurement.XYMeasurement(
            Vec2(100, 200),
        )
    )

    controller.measure()

    check = controller.get()
    assert check.state == "measured"
    assert check.position == (100, 200), "should have the new measured position"
    assert is_ok(check.result), "should have a successful result"

    controller.confirm_measured()

    check = controller.get()
    assert check.state == "done"
    assert check.was_manual is False
    assert check.is_done is True
    assert check.outcome == Outcome.COMPLETED


def test_measure_fail_and_retry_flow(controller: VisualHomeRPC, machine: IMachine):
    # Tests the flow where the measurement fails the first time, but succeeds on a retry
    controller.start()

    check = controller.get()
    assert check.state == "started"

    pstub.method(machine.measure_visual_home_position).return_value = Err(
        measurement.Error(
            "failed",
        )
    )

    controller.measure()

    check = controller.get()
    assert check.state == "errored", "should be in errored state after failed measurement"
    assert not is_ok(check.result), "should have an error result"

    # Retry with a successful measurement
    pstub.method(machine.measure_visual_home_position).return_value = Ok(
        measurement.XYMeasurement(
            Vec2(55, 66),
        )
    )

    controller.measure()

    check = controller.get()
    assert check.state == "measured", "should be in measured state after successful retry"
    assert check.position == (55, 66), "should have the new measured position"
    assert is_ok(check.result), "should have a successful result"

    controller.confirm_measured()

    check = controller.get()
    assert check.state == "done"
    assert check.outcome == Outcome.COMPLETED


def test_measure_and_fail_manual(controller: VisualHomeRPC, machine: IMachine):
    # Tests the flow where the measurement fails, and the operator manually confirms the position
    controller.start()

    check = controller.get()
    assert check.state == "started"

    pstub.method(machine.measure_visual_home_position).return_value = Err(
        measurement.Error(
            "failed",
        )
    )

    controller.measure()

    check = controller.get()
    assert check.state == "errored"
    assert not is_ok(check.result)

    controller.confirm_manual()

    check = controller.get()
    assert check.state == "done"
    assert check.outcome == Outcome.COMPLETED
    assert check.was_manual is True


def test_adjust_position_behavior(controller: VisualHomeRPC, machine: IMachine):
    # Explicit tests for how adjust_position and measure interact, ensuring that the position is restored when a
    # measurement fails and is saved when it succeeds.
    pstub.method(machine.get_visual_home_position).return_value = Vec2(42, 24)

    controller.start()

    pstub.method(machine.measure_visual_home_position).return_value = Err(measurement.Error(message="oh no"))

    controller.measure()

    check = controller.get()
    assert check.state == "errored"
    assert check.initial_position == (42, 24), "should be set from the machine"
    assert check.position == check.initial_position, "position should be restored after failed measurement"

    assert pstub.method(machine.move_head_uncalibrated).last_call == pstub.call(Vec2(42, 24)), (
        "the last move should have been to return to the initial position"
    )

    controller.adjust_position(position=Vec2(50, 50))

    assert controller.get().position == (50, 50), "should move to the adjusted position"
    assert pstub.method(machine.move_head_uncalibrated).last_call == pstub.call(Vec2(50, 50)), (
        "the last move should have been to the adjusted position"
    )

    controller.measure()

    check = controller.get()
    assert check.state == "errored", "should still be errored since the measurement failed again"
    assert check.position == (50, 50), "position should be restored to the adjusted position after failed measurement"
    assert pstub.method(machine.move_head_uncalibrated).last_call == pstub.call(Vec2(50, 50)), (
        "the last move should have been to return to the adjusted position"
    )

    pstub.method(machine.measure_visual_home_position).return_value = Ok(
        measurement.XYMeasurement(
            Vec2(75, 75),
        )
    )

    controller.measure()

    check = controller.get()
    assert check.state == "measured", "should be measured after successful measurement"
    assert check.position == (75, 75), "position should be updated to the successfully measured position"
    assert pstub.method(machine.move_head_uncalibrated).last_call == pstub.call(Vec2(75, 75)), (
        "the last move should have been to the successfully measured position"
    )
