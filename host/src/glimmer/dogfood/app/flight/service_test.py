# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry.angle import Angle
from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.result import Err, Ok
from glimmer.dogfood.app import feeders, job

from .machine import IMachine, create_machine_stub
from .models import AlignedPart, AlignedPartSource, AlignError, CancelReason, PlacementState
from .repository import Repository
from .service import AdvanceStatus, Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def repository(example_job) -> Repository:
    repository = Repository(job=example_job)
    repository.new()
    return repository


@pytest.fixture
def service(repository: Repository, machine: IMachine) -> Service:
    return Service(
        flight=repository,
        machine=machine,
    )


def test_basics(service: Service):
    assert service.advance() == AdvanceStatus.STARTED_FLIGHT
    assert service.advance() == (AdvanceStatus.STARTED_BOARD, "ring-light")

    placement_names = ("D1", "R1", "U1")

    for placement_name in placement_names:
        assert service.advance() == (AdvanceStatus.STARTED_PLACEMENT, "ring-light", placement_name)
        assert service.advance() == (AdvanceStatus.FED_PLACEMENT, "ring-light", placement_name)
        assert service.advance() == (AdvanceStatus.PICKED_PLACEMENT, "ring-light", placement_name)
        assert service.advance() == (AdvanceStatus.ALIGNED_PLACEMENT, "ring-light", placement_name)
        assert service.advance() == (AdvanceStatus.PLACED_PLACEMENT, "ring-light", placement_name)
        assert service.advance() == (AdvanceStatus.COMPLETED_PLACEMENT, "ring-light", placement_name)

    assert service.advance() == (AdvanceStatus.COMPLETED_BOARD, "ring-light")
    assert service.advance() == AdvanceStatus.COMPLETED_FLIGHT


def advance_until(service: Service, status: AdvanceStatus):
    while service.advance().status != status:
        pass


def test_continue_if_feed_fails(service: Service, machine: IMachine):
    def feed(part: job.Part):
        if part.name == "R-0805-330R":
            return Err(feeders.FeederError("simulated feeder error"))
        return Ok(
            feeders.FedPart(
                feeder_type="stub",
                feeder_name="stub_feeder",
                part_name="stub",
                pick_position=Vec3(1, 2, 3),
            )
        )

    pstub.method(machine.feed).side_effect = feed

    advance_until(service, AdvanceStatus.COMPLETED_FLIGHT)

    flight = service.flight.get()

    placement = flight.boards["ring-light"].placements["R1"]
    assert placement.state == PlacementState.CANCELLED, "should have cancelled R1"
    assert placement.discard_count == 0, "should not have been discarded, since it was never picked"
    assert placement.discard_reason is None, "should not have been discarded, since it was never picked"
    assert placement.cancel_reason == CancelReason.FEED_FAILED, "should have been cancelled due to feed failure"

    placement = flight.boards["ring-light"].placements["U1"]
    assert placement.state == PlacementState.COMPLETED, "should have still completed U1"


def test_continue_if_pick_fails(service: Service, machine: IMachine):
    def pick(part: job.Part, pick_position: Vec3):
        if part.name == "R-0805-330R":
            return Err(RuntimeError("simulated pick error"))
        return Ok(None)

    pstub.method(machine.pick).side_effect = pick

    advance_until(service, AdvanceStatus.COMPLETED_FLIGHT)

    flight = service.flight.get()

    placement = flight.boards["ring-light"].placements["R1"]
    assert placement.state == PlacementState.CANCELLED, "should have cancelled R1"
    assert placement.discard_count == 1, (
        "should have been discarded, since an attempted pick could still have something on the nozzle"
    )
    assert placement.discard_reason is CancelReason.PICK_FAILED, "should have been discarded due to pick failure"
    assert placement.cancel_reason == CancelReason.PICK_FAILED, "should have been cancelled due to pick failure"

    placement = flight.boards["ring-light"].placements["U1"]
    assert placement.state == PlacementState.COMPLETED, "should have still completed U1"


def test_continue_if_align_fails(service: Service, machine: IMachine):
    def visual_align(part: job.Part, pose, detection_options):
        if part.name == "R-0805-330R":
            return Err(AlignError(message="simulated align error"))
        return Ok(
            AlignedPart(
                source=AlignedPartSource.VISUAL,
                offset=Vec2(1, 2),
                rotation=Angle(degrees=45),
            )
        )

    pstub.method(machine.visual_align).side_effect = visual_align

    advance_until(service, AdvanceStatus.COMPLETED_FLIGHT)

    flight = service.flight.get()

    placement = flight.boards["ring-light"].placements["R1"]
    assert placement.state == PlacementState.CANCELLED, "should have cancelled R1"
    assert placement.discard_count == 1, "should have been discarded, since it was picked"
    assert placement.discard_reason is CancelReason.ALIGN_FAILED, "should have been discarded due to align failure"
    assert placement.cancel_reason == CancelReason.ALIGN_FAILED, "should have been cancelled due to align failure"

    placement = flight.boards["ring-light"].placements["U1"]
    assert placement.state == PlacementState.COMPLETED, "should have still completed U1"
