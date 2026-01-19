# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry.angle import Angle
from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.result import Err, Ok, is_err, is_ok
from glimmer.dogfood.app import feeders, job

from .machine import IMachine, create_machine_stub
from .models import AlignedPart, AlignedPartSource, AlignError, BoardState, CancelReason, PlacementState
from .repository import Repository
from .service import AdvanceOutcome, AdvanceResultComparable, Service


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


PLACEMENT_NAMES = ("D1", "R1", "U1")


def test_basics(service: Service):
    assert service.advance() == AdvanceOutcome.STARTED_FLIGHT
    assert service.advance() == (AdvanceOutcome.STARTED_BOARD, "ring-light")

    for placement_name in PLACEMENT_NAMES:
        assert service.advance() == (AdvanceOutcome.STARTED_PLACEMENT, "ring-light", placement_name)
        assert service.advance() == (AdvanceOutcome.FED_PLACEMENT, "ring-light", placement_name)
        assert service.advance() == (AdvanceOutcome.PICKED_PLACEMENT, "ring-light", placement_name)
        assert service.advance() == (AdvanceOutcome.ALIGNED_PLACEMENT, "ring-light", placement_name)
        assert service.advance() == (AdvanceOutcome.PLACED_PLACEMENT, "ring-light", placement_name)
        assert service.advance() == (AdvanceOutcome.COMPLETED_PLACEMENT, "ring-light", placement_name)

    assert service.advance() == (AdvanceOutcome.COMPLETED_BOARD, "ring-light")
    assert service.advance() == AdvanceOutcome.COMPLETED_FLIGHT


def advance_until(service: Service, status: AdvanceResultComparable):
    while new := service.advance():
        if new == status:
            return
        if new == AdvanceOutcome.FLIGHT_DONE:
            msg = f"flight completed before reaching {status!r}"
            raise AssertionError(msg)


def test_cancel_current_placement_no_discard(service: Service):
    advance_until(service, (AdvanceOutcome.FED_PLACEMENT, "ring-light", "R1"))

    placement = service.cancel_current_placement()

    assert placement.job.name == "R1"
    assert placement.state == PlacementState.CANCELLED, "should have been cancelled"
    assert placement.discard_count == 0, "should not have been discarded, since it was never picked"
    assert placement.discard_reason is None, "should not have been discarded, since it was never picked"
    assert placement.cancel_reason is CancelReason.OPERATOR, "should have been cancelled due to operator action"

    advance_until(service, AdvanceOutcome.COMPLETED_FLIGHT)

    flight = service.flight.get()
    board = flight.boards["ring-light"]

    # R1 should still be cancelled
    assert board.placements["R1"].state == PlacementState.CANCELLED

    # All other placements should be done
    assert board.placements["D1"].state == PlacementState.COMPLETED
    assert board.placements["U1"].state == PlacementState.COMPLETED


def test_cancel_current_placement_discard(service: Service):
    advance_until(service, (AdvanceOutcome.PICKED_PLACEMENT, "ring-light", "R1"))

    placement = service.cancel_current_placement()

    assert placement.job.name == "R1"
    assert placement.state == PlacementState.CANCELLED, "should have been cancelled"
    assert placement.discard_count == 1, "should have been discarded, since it had been picked"
    assert placement.discard_reason is CancelReason.OPERATOR, "should have been discarded due to operator action"
    assert placement.cancel_reason is CancelReason.OPERATOR, "should have been cancelled due to operator action"

    advance_until(service, AdvanceOutcome.COMPLETED_FLIGHT)

    flight = service.flight.get()
    board = flight.boards["ring-light"]

    # R1 should still be cancelled
    assert board.placements["R1"].state == PlacementState.CANCELLED

    # All other placements should be done
    assert board.placements["D1"].state == PlacementState.COMPLETED
    assert board.placements["U1"].state == PlacementState.COMPLETED


def test_cancel_later_placement(service: Service):
    advance_until(service, (AdvanceOutcome.FED_PLACEMENT, "ring-light", "R1"))

    placement = service.cancel_placement("ring-light", "U1")
    assert placement.job.name == "U1"
    assert placement.cancel_reason is CancelReason.OPERATOR
    assert placement.state == PlacementState.CANCELLED
    assert placement.discard_count == 0, "never picked, so shouldn't be discarded"

    advance_until(service, AdvanceOutcome.COMPLETED_FLIGHT)

    flight = service.flight.get()
    board = flight.boards["ring-light"]

    assert board.placements["D1"].state == PlacementState.COMPLETED
    assert board.placements["R1"].state == PlacementState.COMPLETED
    assert board.placements["U1"].state == PlacementState.CANCELLED, "should still be cancelled after flight complete"


def test_cancel_prior_placement(service: Service):
    advance_until(service, (AdvanceOutcome.FED_PLACEMENT, "ring-light", "R1"))

    placement = service.cancel_placement("ring-light", "D1")
    assert placement.job.name == "D1"
    assert placement.state == PlacementState.COMPLETED, (
        "should still be completed, as cancelling a completed placement should have no effect"
    )
    assert placement.cancel_reason is None
    assert placement.discard_count == 0

    advance_until(service, AdvanceOutcome.COMPLETED_FLIGHT)

    flight = service.flight.get()
    board = flight.boards["ring-light"]

    # All placements should be done, since D1 was already done
    assert board.placements["D1"].state == PlacementState.COMPLETED
    assert board.placements["R1"].state == PlacementState.COMPLETED
    assert board.placements["U1"].state == PlacementState.COMPLETED


def test_cancel_current_board(service: Service):
    advance_until(service, (AdvanceOutcome.PICKED_PLACEMENT, "ring-light", "R1"))

    board = service.cancel_current_board()

    assert board.state == BoardState.CANCELLED

    assert board.placements["D1"].state == PlacementState.COMPLETED, (
        "D1 should be completed, as it was done before cancelling the board"
    )
    assert board.placements["R1"].state == PlacementState.CANCELLED
    assert board.placements["R1"].discard_count == 1, "R1 should be discarded, as it had been picked"
    assert board.placements["U1"].state == PlacementState.CANCELLED


def create_feed_err():
    return Err(feeders.FeederError("simulated feeder error"))


def create_feed_ok():
    return Ok(
        feeders.FedPart(
            feeder_type="stub",
            feeder_name="stub_feeder",
            part_name="stub",
            pick_position=Vec3(1, 2, 3),
        )
    )


def test_continue_if_feed_fails(service: Service, machine: IMachine):
    def feed(part: job.Part):
        if part.name == "R-0805-330R":
            return create_feed_err()
        return create_feed_ok()

    pstub.method(machine.feed).side_effect = feed

    advance_until(service, AdvanceOutcome.COMPLETED_FLIGHT)

    flight = service.flight.get()

    placement = flight.boards["ring-light"].placements["R1"]
    assert placement.state == PlacementState.CANCELLED, "should have cancelled R1"
    assert placement.discard_count == 0, "should not have been discarded, since it was never picked"
    assert placement.discard_reason is None, "should not have been discarded, since it was never picked"
    assert placement.cancel_reason == CancelReason.FEED_FAILED, "should have been cancelled due to feed failure"

    placement = flight.boards["ring-light"].placements["U1"]
    assert placement.state == PlacementState.COMPLETED, "should have still completed U1"


def create_pick_err():
    return Err(RuntimeError("simulated pick error"))


def create_pick_ok():
    return Ok(None)


def test_continue_if_pick_fails(service: Service, machine: IMachine):
    def pick(part: job.Part, pick_position: Vec3):
        if part.name == "R-0805-330R":
            return create_pick_err()
        return create_pick_ok()

    pstub.method(machine.pick).side_effect = pick

    advance_until(service, AdvanceOutcome.COMPLETED_FLIGHT)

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


def create_align_err():
    return Err(AlignError(message="simulated align error"))


def create_align_ok():
    return Ok(
        AlignedPart(
            source=AlignedPartSource.VISUAL,
            offset=Vec2(1, 2),
            rotation=Angle(degrees=45),
        )
    )


def test_continue_if_align_fails(service: Service, machine: IMachine):
    def visual_align(part: job.Part, pose, detection_options):
        if part.name == "R-0805-330R":
            return create_align_err()
        return create_align_ok()

    pstub.method(machine.visual_align).side_effect = visual_align

    advance_until(service, AdvanceOutcome.COMPLETED_FLIGHT)

    flight = service.flight.get()

    placement = flight.boards["ring-light"].placements["R1"]
    assert placement.state == PlacementState.CANCELLED, "should have cancelled R1"
    assert placement.discard_count == 1, "should have been discarded, since it was picked"
    assert placement.discard_reason is CancelReason.ALIGN_FAILED, "should have been discarded due to align failure"
    assert placement.cancel_reason == CancelReason.ALIGN_FAILED, "should have been cancelled due to align failure"

    placement = flight.boards["ring-light"].placements["U1"]
    assert placement.state == PlacementState.COMPLETED, "should have still completed U1"


def test_retry_after_feed_fails(service: Service, machine: IMachine):
    def feed(part: job.Part):
        if part.name == "R-0805-330R":
            return create_feed_err()
        return create_feed_ok()

    pstub.method(machine.feed).side_effect = feed

    advance_until(service, (AdvanceOutcome.FED_PLACEMENT, "ring-light", "R1"))

    flight = service.flight.get()
    placement = flight.boards["ring-light"].placements["R1"]

    assert placement.state == PlacementState.FEED_FAILED, "should be marked as feed failed"
    assert is_err(placement.feed_result)
    assert placement.feed_count == 1, "should have been fed once"
    assert placement.discard_count == 0, "should not have been discarded"

    pstub.method(machine.feed).side_effect = lambda **_: create_feed_ok()

    placement = service.feed()

    assert placement.state == PlacementState.FED, "should now be fed"
    assert is_ok(placement.feed_result)
    assert placement.feed_count == 2, "should have been fed twice"

    # Finish the job, make sure that it got placed.

    advance_until(service, AdvanceOutcome.COMPLETED_FLIGHT)

    assert placement.state == PlacementState.COMPLETED, "should have completed the placement once it has a valid feed"
