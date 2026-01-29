# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.common.result import Err, Ok, is_err, is_ok
from glimmer.dogfood.app import feeders, job

from .machine import IMachine, create_machine_stub
from .models import (
    AlignedPart,
    AlignedPartSource,
    AlignError,
    BoardOutcome,
    BoardState,
    FailedReason,
    LastActionType,
    Outcome,
    PickError,
    PlacementOutcome,
    PlacementState,
    State,
)
from .models.last_action import LastActionComparable
from .repository import Repository
from .service import Service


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
    assert service.advance().last_action == LastActionType.STARTED_FLIGHT
    assert service.advance().last_action == (LastActionType.STARTED_BOARD, "ring-light")

    for placement_name in PLACEMENT_NAMES:
        assert service.advance().last_action == (LastActionType.STARTED_PLACEMENT, "ring-light", placement_name)
        assert service.advance().last_action == (LastActionType.FED_PLACEMENT, "ring-light", placement_name)
        assert service.advance().last_action == (LastActionType.PICKED_PLACEMENT, "ring-light", placement_name)
        assert service.advance().last_action == (LastActionType.ALIGNED_PLACEMENT, "ring-light", placement_name)
        assert service.advance().last_action == (LastActionType.PLACED_PLACEMENT, "ring-light", placement_name)
        assert service.advance().last_action == (LastActionType.FINISHED_PLACEMENT, "ring-light", placement_name)

    assert service.advance().last_action == (LastActionType.FINISHED_BOARD, "ring-light")
    assert service.advance().last_action == LastActionType.FINISHED_FLIGHT

    flight = service.flight.get()
    assert flight.state == State.DONE
    assert flight.outcome == Outcome.COMPLETED


def advance_until(service: Service, status: LastActionComparable):
    while new := service.advance().last_action:
        if new == status:
            return
        if new == LastActionType.FLIGHT_DONE:
            msg = f"flight completed before reaching {status!r}"
            raise AssertionError(msg)


def test_cancel_current_placement_no_discard(service: Service):
    advance_until(service, (LastActionType.FED_PLACEMENT, "ring-light", "R1"))

    placement = service.cancel_current_placement()

    assert placement is not None
    assert placement.job.name == "R1"
    assert placement.state == PlacementState.DONE
    assert placement.outcome == PlacementOutcome.CANCELLED, "should have been cancelled"
    assert placement.discard_count == 0, "should not have been discarded, since it was never picked"

    advance_until(service, LastActionType.FINISHED_FLIGHT)

    flight = service.flight.get()
    board = flight.boards["ring-light"]

    # R1 should still be cancelled
    assert board.placements["R1"].outcome == PlacementOutcome.CANCELLED

    # All other placements should be placed
    assert board.placements["D1"].outcome == PlacementOutcome.PLACED
    assert board.placements["U1"].outcome == PlacementOutcome.PLACED

    assert flight.outcome == Outcome.PARTIALLY_COMPLETED, "flight should be partially completed due to cancellation"


def test_cancel_current_placement_discard(service: Service):
    advance_until(service, (LastActionType.PICKED_PLACEMENT, "ring-light", "R1"))

    placement = service.cancel_current_placement()

    assert placement is not None
    assert placement.job.name == "R1"
    assert placement.state == PlacementState.DONE
    assert placement.outcome == PlacementOutcome.CANCELLED, "should have been cancelled"
    assert placement.discard_count == 1, "should have been discarded, since it had been picked"

    advance_until(service, LastActionType.FINISHED_FLIGHT)

    flight = service.flight.get()
    board = flight.boards["ring-light"]

    # R1 should still be cancelled
    assert board.placements["R1"].outcome == PlacementOutcome.CANCELLED

    # All other placements should be placed
    assert board.placements["D1"].outcome == PlacementOutcome.PLACED
    assert board.placements["U1"].outcome == PlacementOutcome.PLACED

    assert flight.outcome == Outcome.PARTIALLY_COMPLETED, "flight should be partially completed due to cancellation"


def test_cancel_later_placement(service: Service):
    advance_until(service, (LastActionType.FED_PLACEMENT, "ring-light", "R1"))

    placement = service.cancel_placement("ring-light", "U1")
    assert placement.job.name == "U1"
    assert placement.state == PlacementState.DONE
    assert placement.outcome == PlacementOutcome.CANCELLED
    assert placement.discard_count == 0, "never picked, so shouldn't be discarded"

    advance_until(service, LastActionType.FINISHED_FLIGHT)

    flight = service.flight.get()
    board = flight.boards["ring-light"]

    assert board.placements["D1"].outcome == PlacementOutcome.PLACED
    assert board.placements["R1"].outcome == PlacementOutcome.PLACED
    assert board.placements["U1"].outcome == PlacementOutcome.CANCELLED, (
        "should still be cancelled after flight complete"
    )

    assert flight.outcome == Outcome.PARTIALLY_COMPLETED, "flight should be partially completed due to cancellation"


def test_cancel_prior_placement(service: Service):
    advance_until(service, (LastActionType.FED_PLACEMENT, "ring-light", "R1"))

    placement = service.cancel_placement("ring-light", "D1")
    assert placement.job.name == "D1"
    assert placement.outcome == PlacementOutcome.PLACED, (
        "should still be placed, as cancelling a finished placement should have no effect"
    )
    assert placement.discard_count == 0

    advance_until(service, LastActionType.FINISHED_FLIGHT)

    flight = service.flight.get()
    board = flight.boards["ring-light"]

    # All placements should be done, since D1 was already done
    assert board.placements["D1"].outcome == PlacementOutcome.PLACED
    assert board.placements["R1"].outcome == PlacementOutcome.PLACED
    assert board.placements["U1"].outcome == PlacementOutcome.PLACED

    assert flight.outcome == Outcome.COMPLETED, (
        "since the cancelled placement was already done, flight should be (fully) completed"
    )


def test_cancel_current_board(service: Service):
    advance_until(service, (LastActionType.PICKED_PLACEMENT, "ring-light", "R1"))

    board = service.cancel_current_board()

    assert board.state == BoardState.DONE
    assert board.outcome == BoardOutcome.CANCELLED, "board should be cancelled"

    assert board.placements["D1"].outcome == PlacementOutcome.PLACED, (
        "D1 should be placed, as it was done before cancelling the board"
    )
    assert board.placements["R1"].outcome == PlacementOutcome.CANCELLED
    assert board.placements["R1"].discard_count == 1, "R1 should be discarded, as it had been picked"
    assert board.placements["U1"].outcome == PlacementOutcome.CANCELLED

    advance_until(service, LastActionType.FINISHED_FLIGHT)

    flight = service.flight.get()

    assert flight.outcome == Outcome.PARTIALLY_COMPLETED, (
        "flight should be partially completed due to board cancellation"
    )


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

    advance_until(service, LastActionType.FINISHED_FLIGHT)

    flight = service.flight.get()

    placement = flight.boards["ring-light"].placements["R1"]
    assert placement.state == PlacementState.DONE, "should be done"
    assert placement.outcome == PlacementOutcome.FAILED, "should have marked R1 as failed"
    assert placement.failed_reason == FailedReason.FEED, "should have failed due to feed failure"
    assert placement.discard_count == 0, "should not have been discarded, since it was never picked"

    placement = flight.boards["ring-light"].placements["U1"]
    assert placement.outcome == PlacementOutcome.PLACED, "should have still completed U1"

    assert flight.outcome == Outcome.PARTIALLY_COMPLETED, "flight should be partially completed due to failed placement"


def create_pick_err():
    return Err(PickError(message="simulated pick error"))


def create_pick_ok():
    return Ok(None)


def test_continue_if_pick_fails(service: Service, machine: IMachine):
    # Similar to test_continue_if_feed_fails, but pick failure should trigger a discard.

    def pick(part: job.Part, pick_position: Vec3):
        if part.name == "R-0805-330R":
            return create_pick_err()
        return create_pick_ok()

    pstub.method(machine.pick).side_effect = pick

    advance_until(service, LastActionType.FINISHED_FLIGHT)

    flight = service.flight.get()

    placement = flight.boards["ring-light"].placements["R1"]

    assert placement.outcome == PlacementOutcome.FAILED, "should have marked R1 as failed"
    assert placement.failed_reason == FailedReason.PICK, "should have failed due to pick failure"
    assert placement.discard_count == 1, (
        "should have been discarded, since an attempted pick could still have something on the nozzle"
    )

    placement = flight.boards["ring-light"].placements["U1"]
    assert placement.outcome == PlacementOutcome.PLACED, "should have still completed U1"

    assert flight.outcome == Outcome.PARTIALLY_COMPLETED, "flight should be partially completed due to failed placement"


def create_align_err():
    return Err(AlignError(message="simulated align error"))


def create_align_ok():
    return Ok(
        AlignedPart(
            source=AlignedPartSource.VISUAL,
            nozzle="primary",
            reference=Vec3.zero(),
            position=Vec3(1, 2, 0),
            rotation=Angle(degrees=45),
        )
    )


def test_continue_if_align_fails(service: Service, machine: IMachine):
    # Similar to test_continue_if_pick_fails, align failure should also trigger a discard.
    def visual_align(part: job.Part, pose, detection_options):
        if part.name == "R-0805-330R":
            return create_align_err()
        return create_align_ok()

    pstub.method(machine.visual_align).side_effect = visual_align

    advance_until(service, LastActionType.FINISHED_FLIGHT)

    flight = service.flight.get()

    placement = flight.boards["ring-light"].placements["R1"]
    assert placement.outcome == PlacementOutcome.FAILED, "should have marked R1 as failed"
    assert placement.failed_reason == FailedReason.ALIGN, "should have failed due to align failure"
    assert placement.discard_count == 1, "should have been discarded, since it was picked"

    placement = flight.boards["ring-light"].placements["U1"]
    assert placement.outcome == PlacementOutcome.PLACED, "should have still completed U1"

    assert flight.outcome == Outcome.PARTIALLY_COMPLETED, "flight should be partially completed due to failed placement"


def test_retry_after_feed_fails(service: Service, machine: IMachine):
    def feed(part: job.Part):
        if part.name == "R-0805-330R":
            return create_feed_err()
        return create_feed_ok()

    pstub.method(machine.feed).side_effect = feed

    advance_until(service, (LastActionType.FED_PLACEMENT, "ring-light", "R1"))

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

    advance_until(service, LastActionType.FINISHED_FLIGHT)

    assert placement.outcome == PlacementOutcome.PLACED, "should have completed the placement once it has a valid feed"


def test_mark_pick_failed(service: Service, machine: IMachine):
    advance_until(service, (LastActionType.PICKED_PLACEMENT, "ring-light", "R1"))

    flight = service.flight.get()
    placement = flight.boards["ring-light"].placements["R1"]

    assert placement.state == PlacementState.PICKED, "should be picked"

    placement = service.mark_pick_failed()

    assert placement.state == PlacementState.PICK_FAILED, "should be marked as pick failed"

    # Retry pick
    placement = service.pick()
    assert placement.state == PlacementState.PICKED, "should be picked"


def test_operator_align(service: Service):
    advance_until(service, LastActionType.ALIGNED_PLACEMENT)

    flight = service.flight.get()
    placement = flight.expect_current_placement

    assert placement.state == PlacementState.ALIGNED, "should be aligned"

    new_position = Vec2(1, 2)
    new_rotation = Angle(degrees=15)

    placement = service.adjust_alignment(
        position=new_position,
        rotation=new_rotation,
    )

    assert placement.state == PlacementState.ALIGN_REVIEW, "should now be in align review state"
    assert placement.aligned_part is not None
    assert placement.aligned_part.position.xy == new_position, "should have updated position"
    assert placement.aligned_part.rotation == new_rotation, "should have updated rotation"

    placement = service.confirm_aligned()

    assert placement.state == PlacementState.ALIGNED, "should be back in aligned state"
    assert placement.aligned_part is not None
    assert placement.aligned_part.source == AlignedPartSource.OPERATOR
    assert placement.aligned_part.position.xy == new_position
    assert placement.aligned_part.rotation == new_rotation


def test_align_review_and_advance(service: Service):
    advance_until(service, LastActionType.ALIGNED_PLACEMENT)

    service.adjust_alignment(Vec2(1, 2), Angle(degrees=15))

    # If advance is called, the alignment should be confirmed and then placed
    last = service.advance().last_action

    assert last == (LastActionType.PLACED_PLACEMENT, "ring-light", "D1")
