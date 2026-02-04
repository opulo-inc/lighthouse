# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, replace

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.common.result import Err, Ok, is_err, is_err_type, is_ok
from glimmer.common.statemachine import InvalidStateError
from glimmer.dogfood.app import feeders, job
from glimmer.dogfood.app.flight.models.placement import DetectionOptions, FeedError, PickedBy, PickedPart, Placement

from .machine import IMachine, create_machine_stub
from .models import (
    AlignedBy,
    AlignedPart,
    AlignError,
    BoardOutcome,
    BoardState,
    FailedReason,
    Flight,
    LastActionType,
    Outcome,
    PickError,
    PlacementOutcome,
    PlacementState,
    State,
)
from .models.last_action import LastActionComparable
from .service import Service
from .store import StoreStub


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def store(example_job: job.Job) -> StoreStub:
    store = StoreStub(
        job_=example_job,
        flight_=Flight(job=example_job),
    )
    return store


@pytest.fixture
def service(store: StoreStub, machine: IMachine) -> Service:
    return Service(
        store=store,
        machine=machine,
    )


def test_basics(service: Service):
    assert service.advance().last_action == LastActionType.STARTED_FLIGHT
    assert service.advance().last_action == (LastActionType.STARTED_BOARD, "ring-light")

    for placement_name in ("D1", "R1", "U1"):
        assert service.advance().last_action == (LastActionType.STARTED_PLACEMENT, "ring-light", placement_name)
        assert service.advance().last_action == (LastActionType.FED_PLACEMENT, "ring-light", placement_name)
        assert service.advance().last_action == (LastActionType.PICKED_PLACEMENT, "ring-light", placement_name)
        assert service.advance().last_action == (LastActionType.ALIGNED_PLACEMENT, "ring-light", placement_name)
        assert service.advance().last_action == (LastActionType.PLACED_PLACEMENT, "ring-light", placement_name)
        assert service.advance().last_action == (LastActionType.FINISHED_PLACEMENT, "ring-light", placement_name)

    assert service.advance().last_action == (LastActionType.FINISHED_BOARD, "ring-light")
    assert service.advance().last_action == LastActionType.FINISHED_FLIGHT

    flight = service.get()
    assert flight.state == State.DONE
    assert flight.outcome == Outcome.COMPLETED


FED_PART = feeders.FedPart(
    feeder_type="photon",
    feeder_name="photon:1",
    part_name="stub",
    pick_position=Vec3(1, 2, 3),
)

ALIGNED_PART = AlignedPart(
    by=AlignedBy.MACHINE,
    nozzle="primary",
    reference=Vec3.zero(),
    position=Vec3(1, 2, 0),
    rotation=Angle(degrees=45),
)
R1_PART_NAME = "R-0805-330R"


@dataclass
class Helper:
    service: Service
    machine: IMachine
    store: StoreStub

    err_on_r1_feed: bool = False
    err_on_r1_pick: bool = False
    err_on_r1_align: bool = False

    def __post_init__(self):
        pstub.method(self.machine.feeder_name_for_part).return_value = "photon:1"

        def feed(part: job.Part):
            if self.err_on_r1_feed and part.name == R1_PART_NAME:
                return Err(feeders.FeederError("simulated feeder error"))
            return Ok(replace(FED_PART, part_name=part.name))

        pstub.method(self.machine.feed).side_effect = feed

        def pick(part: job.Part, pick_position: Vec3):
            if self.err_on_r1_pick and part.name == R1_PART_NAME:
                return Err(PickError(message="simulated pick error"))
            return Ok(PickedPart(by=PickedBy.MACHINE, position=pick_position))

        pstub.method(self.machine.pick).side_effect = pick

        def visual_align(part: job.Part, pose, detection_options: DetectionOptions):
            if self.err_on_r1_align and part.name == R1_PART_NAME:
                return Err(AlignError(message="simulated align error"))
            return Ok(replace(ALIGNED_PART, detection_options=detection_options))

        pstub.method(self.machine.visual_align).side_effect = visual_align

        pstub.method(self.machine.start_operator_align).return_value = replace(
            ALIGNED_PART,
            by=AlignedBy.OPERATOR,
        )

    @property
    def flight(self) -> Flight:
        return self.service.get()

    @property
    def r1(self) -> Placement:
        return self.flight.boards["ring-light"].placements["R1"]

    @property
    def u1(self) -> Placement:
        return self.flight.boards["ring-light"].placements["U1"]

    @property
    def d1(self) -> Placement:
        return self.flight.boards["ring-light"].placements["D1"]

    @property
    def photon1(self) -> job.Feeder:
        return self.store.job().feeders["photon:1"]

    def advance_until(self, action: LastActionComparable) -> None:
        while new := self.service.advance().last_action:
            if new == action:
                return
            if new == LastActionType.FLIGHT_DONE:
                msg = f"flight completed before reaching {action!r}"
                raise AssertionError(msg)

    def advance_until_finished(self) -> Flight:
        self.advance_until(LastActionType.FINISHED_FLIGHT)
        return self.flight

    def assert_partially_completed(self):
        assert self.flight.outcome == Outcome.PARTIALLY_COMPLETED, (
            "flight should be partially completed due to failed placement"
        )

    def assert_completed(self):
        assert self.flight.outcome == Outcome.COMPLETED

    def advance_until_r1(self, action: LastActionType) -> Placement:
        self.advance_until((action, "ring-light", "R1"))
        return self.r1

    def advance_until_r1_fed(self):
        return self.advance_until_r1(LastActionType.FED_PLACEMENT)

    def advance_until_r1_picked(self):
        return self.advance_until_r1(LastActionType.PICKED_PLACEMENT)

    def advance_until_r1_aligned(self):
        return self.advance_until_r1(LastActionType.ALIGNED_PLACEMENT)

    def advance_until_r1_placed(self):
        return self.advance_until_r1(LastActionType.PLACED_PLACEMENT)


@pytest.fixture
def h(service: Service, machine: IMachine, store: StoreStub) -> Helper:
    return Helper(service=service, machine=machine, store=store)


class TestFeed:
    def test_fail_then_advance(self, h: Helper):
        h.err_on_r1_feed = True
        h.advance_until_finished()

        placement = h.r1
        assert placement.state == PlacementState.DONE, "should be done"
        assert placement.outcome == PlacementOutcome.FAILED, "should have marked R1 as failed"
        assert placement.failed_reason == FailedReason.FEED, "should have failed due to feed failure"
        assert placement.discard_count == 0, "should not have been discarded, since it was never picked"

        assert h.u1.outcome == PlacementOutcome.PLACED, "should have still completed U1"

        h.assert_partially_completed()

    def test_fail_then_retry(self, h: Helper, service: Service):
        # Expectation: Operator should be able to retry a failed feed
        h.err_on_r1_feed = True
        placement = h.advance_until_r1_fed()

        assert placement.state == PlacementState.FEED_FAILED, "should be marked as feed failed"
        assert is_err(placement.feed_result)
        assert placement.feed_count == 1, "should have been fed once"
        assert placement.discard_count == 0, "should not have been discarded"

        h.err_on_r1_feed = False
        placement = service.retry_feed()

        assert placement.state == PlacementState.FED, "should now be fed"
        assert placement.feed_count == 2, "should have been fed twice"
        assert placement.discard_count == 0, "should not have been discarded"

    def test_ok_then_retry(self, h: Helper, service: Service, machine: IMachine):
        # Expectation: Operator should be able to retry a successful feed, because the operator knows best. :)
        placement = h.advance_until_r1_fed()

        assert placement.state == PlacementState.FED, "should be fed"

        placement = service.retry_feed()
        assert placement.state == PlacementState.FED, "should be fed"
        assert placement.feed_count == 2, "should have been fed twice"
        assert placement.discard_count == 0, "should not have been discarded"


class TestFeedTakeover:
    def setup(self, h: Helper, *, ok: bool = True):
        h.err_on_r1_feed = not ok
        h.advance_until_r1_fed()

        placement = h.service.takeover_feed()

        assert placement.state == PlacementState.OPERATOR_FEED, "takeover should put it in the operator feed state"

        if ok:
            assert placement.fed_part is not None, "should still have the fed part"

    def test_ok_then_advance(self, h: Helper, service: Service):
        # Expectation: Attempting to advance after a takeover should raise an error.
        self.setup(h)
        with pytest.raises(InvalidStateError):
            service.advance()

    def test_ok_then_abandon(self, h: Helper, service: Service):
        # Expectation: Operator can abandon the placement after takeover, which should mark it as feed failed.
        self.setup(h)

        placement = service.abandon_feed()

        assert placement.state == PlacementState.FEED_FAILED, "should be marked as feed failed"
        assert is_err_type(placement.feed_result, FeedError), "should have a feed error"
        assert "operator" in placement.feed_result.error.message

    def test_ok_then_confirm(self, h: Helper, service: Service):
        # Expectation: Operator can confirm the feed after takeover, which should mark it as successfully fed.
        self.setup(h)

        placement = service.confirm_fed()

        assert placement.state == PlacementState.FED, "should be back in fed state"
        assert is_ok(placement.feed_result), "should have a successful feed result"

    def test_fail_then_confirm(self, h: Helper, service: Service):
        # Expectation: If the feed failed before takeover, it shouldn't be possible to confirm after takeover.
        # NOTE: In the future it might make sense to allow the operator to do this, but at the moment we don't have
        # a pick position to work with if feed failed.
        self.setup(h, ok=False)

        with pytest.raises(InvalidStateError):
            service.confirm_fed()

    def test_ok_then_retry(self, h: Helper, service: Service):
        self.setup(h)

        placement = service.retry_feed()

        assert placement.state == PlacementState.FED, "should be marked as fed"
        assert is_ok(placement.feed_result), "should have a successful feed result"
        assert placement.feed_count == 2, "should have been fed twice"


class TestPick:
    def test_ok_then_retry(self, h: Helper, service: Service):
        # Expectation: Operator should be able to retry a successful pick, because the operator knows best. :)
        # This should cause a discard, since there might be a part on the nozzle.
        r1 = h.advance_until_r1_picked()

        assert r1.state == PlacementState.PICKED, "should be picked"

        placement = service.retry_pick()
        assert placement.state == PlacementState.PICKED, "should be picked"
        assert placement.pick_count == 2, "should have been picked twice"
        assert placement.discard_count == 1, "should have been discarded once"

    def test_ok_then_discard(self, h: Helper, service: Service):
        # Expectation: Operator should be able to discard a successfully picked part.
        r1 = h.advance_until_r1_picked()

        assert r1.state == PlacementState.PICKED, "should be picked"

        placement = service.discard()

        assert placement.state == PlacementState.DISCARDED, "should be discarded"
        assert placement.discard_count == 1, "should have been discarded once"

    def test_fail_then_advance(self, h: Helper):
        # Expectation: Advancing after pick failure should trigger a discard since there might be something on the nozzle.
        h.err_on_r1_pick = True
        h.advance_until_finished()

        placement = h.r1

        assert placement.outcome == PlacementOutcome.FAILED, "should have marked R1 as failed"
        assert placement.failed_reason == FailedReason.PICK, "should have failed due to pick failure"
        assert placement.discard_count == 1, (
            "should have been discarded, since an attempted pick could still have something on the nozzle"
        )

        placement = h.u1
        assert placement.outcome == PlacementOutcome.PLACED, "should have still completed U1"

        h.assert_partially_completed()

    def test_fail_then_retry(self, h: Helper, service: Service):
        # Expectation: The operator should be able to retry a failed pick.
        h.err_on_r1_pick = True
        placement = h.advance_until_r1_picked()

        assert placement.state == PlacementState.PICK_FAILED, "should be marked as pick failed"
        assert is_err(placement.pick_result)
        assert placement.pick_count == 1, "should have been picked once"

        h.err_on_r1_pick = False
        placement = service.retry_pick()

        assert placement.state == PlacementState.PICKED, "should now be picked"
        assert is_ok(placement.pick_result)
        assert placement.pick_count == 2, "should have been picked twice"


class TestPickTakeover:
    def setup(self, h: Helper, *, ok: bool = True):
        h.err_on_r1_pick = not ok
        h.advance_until_r1_picked()

        placement = h.service.takeover_pick()

        assert placement.state == PlacementState.OPERATOR_PICK, "takeover should put it in the operator pick state"

    def test_ok_then_advance(self, h: Helper, service: Service):
        # Expectation: Attempting to advance after a takeover should raise an error.
        self.setup(h)
        with pytest.raises(InvalidStateError):
            service.advance()

    def test_ok_then_abandon(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can abandon the placement, which should mark it as pick failed.
        self.setup(h)

        placement = service.abandon_pick()

        assert placement.state == PlacementState.PICK_FAILED, "should be marked as pick failed"
        assert is_err_type(placement.pick_result, PickError), "should have a pick error"
        assert "operator" in placement.pick_result.error.message

        h.advance_until_finished()
        assert placement.discard_count == 1, "should have been discarded upon abandoning pick"

    def test_ok_then_confirm(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can confirm the pick, which should mark it as successfully picked.
        self.setup(h)

        placement = service.confirm_picked()

        assert placement.state == PlacementState.PICKED, "should be marked as picked"
        assert placement.picked_part is not None
        assert placement.picked_part.by == PickedBy.OPERATOR, "should be marked as operator picked"

    def test_fail_then_confirm(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can confirm the pick, even if it failed, which should mark it as
        # successfully picked.
        self.setup(h, ok=False)

        placement = service.confirm_picked()

        assert placement.state == PlacementState.PICKED, "should be marked as picked"
        assert placement.picked_part is not None
        assert placement.picked_part.by == PickedBy.OPERATOR, "should be marked as operator picked"

    def test_ok_then_adjust_then_confirm(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can adjust the pick position, and confirming should mark it as
        # successfully picked with the updated position, and the updated position should be saved back to the feeder.
        self.setup(h)

        adjusted_position = Vec3(3, 4, 5)

        placement = service.adjust_pick_position(adjusted_position)

        assert placement.state == PlacementState.OPERATOR_PICK, "should still be in operator pick state"
        assert placement.pick_position == adjusted_position, "should have updated pick position"
        assert h.store.save_job_count == 0, "should not save the job until the new pick position is confirmed"

        placement = service.confirm_picked()

        assert placement.state == PlacementState.PICKED, "should be marked as picked"
        assert placement.picked_part is not None
        assert placement.picked_part.by == PickedBy.OPERATOR, "should be marked as operator picked"
        assert placement.pick_position == adjusted_position, "should have the adjusted pick position"

        assert h.photon1.pick_position == adjusted_position, "should have updated the pick position"
        assert h.store.save_job_count == 1, "should have saved the job after confirming adjusted pick position"

    def test_ok_then_adjust_then_retry(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can adjust the pick position, and then retry automatic picking,
        # and the automatic pick should use the adjusted pick position.
        self.setup(h)

        adjusted_position = Vec3(3, 4, 5)

        placement = service.adjust_pick_position(adjusted_position)
        placement = service.retry_pick()

        assert placement.state == PlacementState.PICKED, "should be marked as picked"
        assert placement.picked_part is not None
        assert placement.picked_part.by == PickedBy.MACHINE, "should be marked as machine picked"
        assert placement.picked_part.position == adjusted_position, "should have the adjusted pick position"
        assert placement.pick_position == adjusted_position, "should have the adjusted pick position"

    def test_ok_then_retry_pick(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can retry the pick operation.
        self.setup(h)

        placement = service.retry_pick()

        assert placement.state == PlacementState.PICKED, "should be marked as picked"
        assert is_ok(placement.pick_result), "should have a successful pick result"
        assert placement.picked_part is not None
        assert placement.picked_part.by == PickedBy.MACHINE, "should be marked as machine picked"

        assert placement.discard_count == 1, "should have been discarded when retrying a successful pick"

    def test_ok_then_retry_feed(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can retry feeding, which should move the placement back through
        # the feed process.
        self.setup(h)

        placement = service.retry_feed()

        assert placement.state == PlacementState.FED, "should be marked as fed"
        assert is_ok(placement.feed_result), "should have a successful feed result"

        assert placement.discard_count == 1, "should have been discarded when retrying feed"


class TestAlign:
    def test_fail_then_advance(self, h: Helper):
        # Expectation: After an align failure, advancing should discard and fail the placement.
        h.err_on_r1_align = True
        h.advance_until_finished()

        placement = h.r1
        assert placement.outcome == PlacementOutcome.FAILED, "should have marked R1 as failed"
        assert placement.failed_reason == FailedReason.ALIGN, "should have failed due to align failure"
        assert placement.discard_count == 1, "should have been discarded, since it was picked"

        placement = h.u1
        assert placement.outcome == PlacementOutcome.PLACED, "should have still completed U1"

        h.assert_partially_completed()


class TestAlignTakeover:
    def setup(self, h: Helper, *, ok: bool = True):
        h.err_on_r1_align = not ok

        h.advance_until_r1_aligned()
        placement = h.service.takeover_align()

        assert placement.state == PlacementState.OPERATOR_ALIGN, "takeover should put it in the operator align state"

    def test_ok_then_advance(self, h: Helper, service: Service):
        # Expectation: Attempting to advance after a takeover should raise an error.
        self.setup(h)
        with pytest.raises(InvalidStateError):
            service.advance()

    def test_ok_then_abandon(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can abandon the placement, which should mark it as align failed.
        self.setup(h)

        placement = service.abandon_align()

        assert placement.state == PlacementState.ALIGN_FAILED, "should be marked as align failed"
        assert is_err_type(placement.align_result, AlignError), "should have an align error"
        assert "operator" in placement.align_result.error.message

    def test_ok_then_confirm(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can confirm the alignment without changes, which should mark it as
        # successfully aligned, and should retain the original vision align result.
        self.setup(h)

        original_result = h.r1.align_result

        placement = service.confirm_aligned()

        assert placement.state == PlacementState.ALIGNED, "should be back in aligned state"
        assert is_ok(placement.align_result), "should have a successful align result"

        assert placement.aligned_part is not None
        assert placement.aligned_part.by == AlignedBy.MACHINE, "should now be marked as aligned by vision"

        assert placement.machine_align_result is original_result, "should still be the original result"

    def test_fail_then_confirm(self, h: Helper, service: Service):
        # Expectation: After takeover following an align error, the operator can confirm the alignment without changes,
        # which should mark it as successfully aligned, and should retain the original vision align error for
        # reference/reporting.
        self.setup(h, ok=False)

        original_result = h.r1.align_result

        placement = service.confirm_aligned()

        assert placement.state == PlacementState.ALIGNED, "should be back in aligned state"
        assert is_ok(placement.align_result), "should have a successful align result"

        assert placement.aligned_part is not None
        assert placement.aligned_part.by == AlignedBy.OPERATOR, "should now be marked as aligned by operator"

        assert placement.machine_align_result is original_result, "should still be the original vision align result"

    def test_ok_then_adjust_align_then_confirm(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can adjust the alignment position/rotation, and confirming should
        # update the align result to reflect that the operator's changes, while preserving the vision result for
        # reference/reporting.
        self.setup(h)

        new_position = Vec2(3, 4)
        new_rotation = Angle(degrees=15)

        placement = service.adjust_alignment(
            position=new_position,
            rotation=new_rotation,
        )

        assert placement.state == PlacementState.OPERATOR_ALIGN, "should still be in operator align state"
        assert placement.aligned_part is not None
        assert placement.aligned_part.position.xy == new_position, "should have updated position"
        assert placement.aligned_part.rotation == new_rotation, "should have updated rotation"

        placement = service.confirm_aligned()

        assert placement.state == PlacementState.ALIGNED, "should be back in aligned state"
        assert placement.aligned_part is not None
        assert placement.aligned_part.by == AlignedBy.OPERATOR, "should now be marked as aligned by operator"
        assert placement.aligned_part.position.xy == new_position
        assert placement.aligned_part.rotation == new_rotation

        assert placement.machine_align_result is not None, "should still have the vision align result"
        assert placement.machine_align_result is not placement.align_result

    def test_ok_then_adjust_align_then_retry(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can adjust the alignment position/rotation, and then retry automatic alignment.
        # In this case, automatic alignment "forgets" the operator adjustments before retrying.
        # NOTE: It might be useful in the future to allow retrying alignment while keeping the operator adjustments
        # to initial position, but that would require a bit more plumbing through pnp.

        self.setup(h)

        new_position = Vec2(3, 4)
        new_rotation = Angle(degrees=15)
        placement = service.adjust_alignment(
            position=new_position,
            rotation=new_rotation,
        )

        placement = service.retry_align()

        assert placement.state == PlacementState.ALIGNED, "should be back in aligned state"
        assert placement.aligned_part is not None
        assert placement.aligned_part.by == AlignedBy.MACHINE, "should now be marked as aligned automatically"
        assert placement.aligned_part.position.xy != new_position, "should use the automatic alignment position"
        assert placement.aligned_part.rotation != new_rotation
        assert placement.operator_align_result is None, "operator align result should be cleared"

    def test_ok_then_adjust_options_then_retry_ok(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can adjust detection options, and retry automatic alignment, and
        # a successful automatic alignment should update the job part's detection options.
        self.setup(h)

        placement = service.adjust_detection_options(
            DetectionOptions(
                size=42,
                light_sensitivity=3.14,
            )
        )
        assert placement.state == PlacementState.OPERATOR_ALIGN, "should still be in operator align state"
        assert placement.detection_options.size == 42, "should have updated detection options"
        assert placement.detection_options.light_sensitivity == 3.14, "should have updated detection options"

        part = h.r1.part
        assert part.light_sensitivity != 3.14, "should not have modified the job part's detection options yet"
        assert part.size != (42, 42)

        placement = service.retry_align()

        assert placement.state == PlacementState.ALIGNED, "should now be aligned"
        assert is_ok(placement.align_result), "should have a successful align result"

        assert placement.aligned_part is not None
        assert placement.aligned_part.by == AlignedBy.MACHINE, "should be marked as automatically aligned"
        used_options = placement.aligned_part.detection_options
        assert used_options is not None
        assert used_options.size == 42, "should have used the updated detection options"
        assert used_options.light_sensitivity == 3.14

        assert placement.detection_options.size == (42, 42), "should have retained updated detection options"
        assert placement.detection_options.light_sensitivity == 3.14

        assert part.light_sensitivity == 3.14, "should have saved the updated detection options to the job part"
        assert part.size == (42, 42)
        assert h.store.save_job_count == 1, "should have saved the job after updating detection options"

    def test_ok_then_adjust_options_then_retry_err(self, h: Helper, service: Service):
        # Expectation: After takeover, adjusted detection options are not saved if retrying automatic alignment fails.
        self.setup(h)

        service.adjust_detection_options(
            DetectionOptions(
                size=42,
                light_sensitivity=3.14,
            )
        )

        h.err_on_r1_align = True

        placement = service.retry_align()

        assert placement.state == PlacementState.ALIGN_FAILED, "should still be in align failed state"
        assert is_err(placement.align_result), "should have an align error"

        part = h.r1.part
        assert part.light_sensitivity != 3.14, "should not have modified the job part's detection options yet"
        assert part.size != (42, 42)

    def test_retry_feed(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can retry feeding, which should move the placement back through
        # the feed process.
        self.setup(h)

        placement = service.retry_feed()

        assert placement.state == PlacementState.FED, "should be marked as fed"

        assert placement.discard_count == 1, "should have been discarded before retrying feed"

    def test_retry_pick(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can retry picking, which should move the placement back through
        # the pick process.
        self.setup(h)

        placement = service.retry_pick()

        assert placement.state == PlacementState.PICKED, "should be marked as picked"

        assert placement.discard_count == 1, "should have been discarded before retrying pick"


class TestCancelPlacement:
    def check_rest(self, h: Helper):
        h.advance_until_finished()
        # R1 should still be cancelled
        assert h.r1.outcome == PlacementOutcome.CANCELLED

        # All other placements should be placed
        assert h.d1.outcome == PlacementOutcome.PLACED
        assert h.u1.outcome == PlacementOutcome.PLACED

        h.assert_partially_completed()

    def test_after_fed(self, h: Helper, service: Service):
        # Expectation: The operator should be able to cancel the current placement, and doing so before picking should
        # shouldn't cause a discard.
        h.advance_until_r1_fed()

        placement = service.cancel_placement()

        assert placement is not None
        assert placement.job.name == "R1"
        assert placement.state == PlacementState.DONE
        assert placement.outcome == PlacementOutcome.CANCELLED, "should have been cancelled"
        assert placement.discard_count == 0, "should not have been discarded, since it was never picked"

        self.check_rest(h)

    def test_after_picked(self, h: Helper, service: Service):
        # Expectation: The operator should be able to cancel the current placement, and doing so after picking should
        # should cause a discard.
        h.advance_until_r1_picked()

        placement = service.cancel_placement()

        assert placement is not None
        assert placement.job.name == "R1"
        assert placement.state == PlacementState.DONE
        assert placement.outcome == PlacementOutcome.CANCELLED, "should have been cancelled"
        assert placement.discard_count == 1, "should have been discarded, since it had been picked"

        self.check_rest(h)


class TestCancelBoard:
    def test_after_picked(self, h: Helper, service: Service):
        # Expectation: The operator should be able to cancel the current board, and doing so after picking a placement
        # should cause that placement to be discarded, while earlier placements remain as they were, and later
        # placements are marked as skipped.
        h.advance_until_r1_picked()

        board = service.cancel_board()

        assert board is not None
        assert board.state == BoardState.DONE
        assert board.outcome == BoardOutcome.CANCELLED, "board should be cancelled"

        assert h.d1.outcome == PlacementOutcome.PLACED, (
            "D1 should be placed, as it was done before cancelling the board"
        )
        assert h.r1.outcome == PlacementOutcome.CANCELLED
        assert h.r1.discard_count == 1, "R1 should be discarded, as it had been picked"
        assert h.u1.outcome == PlacementOutcome.SKIPPED, "U1 should be skipped, as it was not started"

        h.advance_until_finished()
        h.assert_partially_completed()


class TestSkipPlacement:
    def test_before_start(self, h: Helper, service: Service):
        # Expectation: The operator should be able to skip a placement that hasn't started yet.
        h.advance_until_r1_fed()

        placement = service.skip_placement("ring-light", "U1")
        assert placement.job.name == "U1"
        assert placement.state == PlacementState.DONE
        assert placement.outcome == PlacementOutcome.SKIPPED

        h.advance_until_finished()
        h.assert_partially_completed()

    def test_after_start(self, h: Helper, service: Service):
        # Expectation: The operator should not be able to skip a placement that is already in-progress.
        h.advance_until_r1_fed()

        with pytest.raises(InvalidStateError):
            service.skip_placement("ring-light", "R1")

    def test_after_done(self, h: Helper, service: Service):
        # Expectation: The operator should not be able to skip a placement that is already done.
        h.advance_until_r1_fed()

        # D1 is already done at this point, so skipping shouldn't be allowed
        with pytest.raises(InvalidStateError):
            service.skip_placement("ring-light", "D1")

        assert h.d1.outcome == PlacementOutcome.PLACED, (
            "should still be placed, as cancelling a finished placement should have no effect"
        )

        h.advance_until_finished()

        # All placements should be done, since D1 was already done
        assert h.d1.outcome == PlacementOutcome.PLACED
        assert h.r1.outcome == PlacementOutcome.PLACED
        assert h.u1.outcome == PlacementOutcome.PLACED

        h.assert_completed()


class TestSkipBoard:
    def test_before_start(self, h: Helper, service: Service):
        # Expectation: The operator should be able to skip a board that hasn't started yet.
        board = service.skip_board("ring-light")
        assert board.state == BoardState.DONE
        assert board.outcome == BoardOutcome.SKIPPED

        # all placements should be skipped
        assert h.d1.outcome == PlacementOutcome.SKIPPED
        assert h.r1.outcome == PlacementOutcome.SKIPPED
        assert h.u1.outcome == PlacementOutcome.SKIPPED
