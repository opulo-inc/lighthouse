# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.result import Err, Ok, is_err, is_ok
from glimmer.dogfood2.app import job
from glimmer.dogfood2.app.preflight import measurement
from glimmer.dogfood2.app.preflight.check_repository import CheckRepositoryStub
from glimmer.vision.image import VisionImage

from . import model
from .machine import IMachine, create_machine_stub
from .rpc import Check, FiducialRPC
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def fiducial(example_job_repository: job.RepositoryStub) -> job.Fiducial:
    board = example_job_repository.get().boards["ring-light"]
    fiducial = board.fiducials["FID1"]
    return fiducial


@pytest.fixture
def repository(fiducial: job.Fiducial) -> CheckRepositoryStub:
    return CheckRepositoryStub(
        value=model.Check(
            fiducial=fiducial,
        )
    )


@pytest.fixture
def create_service(machine: IMachine, repository: CheckRepositoryStub) -> Callable[[], Service]:
    def factory():
        return Service(machine=machine, repository=repository)

    return factory


@pytest.fixture
def controller(create_service) -> FiducialRPC:
    return FiducialRPC(create_service=create_service)


def test_get(controller: FiducialRPC):
    response = controller.get()
    assert isinstance(response, Check)
    assert response.state == "initial"


def test_basic_flow(controller: FiducialRPC, machine: IMachine):
    # Runs through the typical workflow where the fiducial just needs requires a single, successful measurement to finish

    check = controller.get()
    assert check.state == "initial"

    controller.start()
    controller.move_to_start()

    check = controller.get()
    assert check.state == "moved_to_start"

    pstub.method(machine.measure_fiducial_position).return_value = Ok(
        measurement.XYMeasurement(
            Vec2(42, 24),
            image=VisionImage.create_empty(),
        )
    )

    controller.measure()

    check = controller.get()
    assert check.state == "measured"
    assert check.position == (42, 24), "should have the measured position"
    assert is_ok(check.result), "should have a successful result"

    # TODO: publish image!

    controller.confirm_measured()

    check = controller.get()
    assert check.state == "done", "should be done after confirming measured"
    assert check.was_manual is False
    assert check.is_done is True
    assert check.outcome == "completed"


def test_measure_fail_and_retry_flow(controller: FiducialRPC, machine: IMachine):
    # Runs through a workflow where the initial measurement fails, then is retried successfully
    controller.start()
    controller.move_to_start()

    pstub.method(machine.measure_fiducial_position).return_value = Err(
        measurement.Error(
            "measurement failed",
        )
    )

    controller.measure()

    check = controller.get()
    assert check.state == "failed", "should in failed state after measurement failure"
    assert is_err(check.result), "should have an error result"

    # Retry measurement with success
    pstub.method(machine.measure_fiducial_position).return_value = Ok(
        measurement.XYMeasurement(
            Vec2(55, 33),
            image=VisionImage.create_empty(),
        )
    )

    controller.measure()

    check = controller.get()
    assert check.state == "measured"
    assert check.position == (55, 33), "should have the measured position"
    assert is_ok(check.result), "should have a successful result"

    controller.confirm_measured()

    check = controller.get()
    assert check.state == "done"
    assert check.was_manual is False
    assert check.is_done is True
    assert check.outcome == "completed"


def test_measure_and_fail_manual_flow(controller: FiducialRPC, machine: IMachine):
    # Tests the flow where the measurement fails, and the operator manually confirms the position
    controller.start()
    controller.move_to_start()

    pstub.method(machine.measure_fiducial_position).return_value = Err(
        measurement.Error(
            "failed",
        )
    )

    controller.measure()

    check = controller.get()
    assert check.state == "failed"
    assert is_err(check.result), "should have an error result"

    controller.confirm_manual()

    check = controller.get()
    assert check.state == "done"
    assert check.position == check.initial_position, (
        "should be the same as the initial position, since it wasn't adjusted"
    )
    assert check.was_manual is True
    assert check.is_done is True
    assert check.outcome == "completed"
