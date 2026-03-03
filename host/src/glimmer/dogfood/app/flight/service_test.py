# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.common.result import is_err, is_err_type, is_ok
from glimmer.common.statemachine import InvalidStateError

from .conftest import Helper
from .machine import IMachine
from .model import (
    AlignedBy,
    BoardOutcome,
    BoardState,
    DetectionOptions,
    FeedError,
    LastActionType,
    MachineAlignedPart,
    OperatorAlignError,
    Outcome,
    PickedBy,
    PickError,
    PlacementOutcome,
    PlacementState,
    State,
    TakeoverState,
)
from .service import Service


def test_basics(service: Service):
    assert service.advance().last_action == LastActionType.STARTED_FLIGHT
    assert service.advance().last_action == (LastActionType.STARTED_BOARD, "ring-light")

    for placement_name in ("D1", "R1", "U1"):
        assert service.advance().last_action == (LastActionType.STARTED_PLACEMENT, "ring-light", placement_name)
        assert service.advance().last_action == (LastActionType.FED, "ring-light", placement_name)
        assert service.advance().last_action == (LastActionType.PICKED, "ring-light", placement_name)
        assert service.advance().last_action == (LastActionType.ALIGNED, "ring-light", placement_name)
        assert service.advance().last_action == (LastActionType.PLACED, "ring-light", placement_name)
        assert service.advance().last_action == (LastActionType.FINISHED_PLACEMENT, "ring-light", placement_name)

    assert service.advance().last_action == (LastActionType.FINISHED_BOARD, "ring-light")
    assert service.advance().last_action == LastActionType.FINISHED_FLIGHT

    flight = service.get()
    assert flight.state == State.DONE
    assert flight.outcome == Outcome.COMPLETED


class TestFeed:
    def test_ok(self, h: Helper):
        h.advance_until_finished()

        placement = h.r1
        assert placement.state == PlacementState.DONE
        assert placement.outcome == PlacementOutcome.PLACED
        assert placement.feed_count == 1
        assert placement.feed_timespan is not None
        assert placement.feeder_name is not None
        assert is_ok(placement.feed_result)
        assert is_ok(placement.machine_feed_result)
        assert placement.operator_feed_result is None, (
            "should not have an operator feed result for a successful machine feed"
        )

        h.assert_completed()

    def test_fail_then_advance(self, h: Helper):
        h.err_on_r1_feed = True
        h.advance_until_finished()

        placement = h.r1
        assert placement.state == PlacementState.DONE
        assert placement.outcome == PlacementOutcome.FAILED, "should have marked R1 as failed"
        assert placement.failed_reason == PlacementState.FEED_FAILED, "should have failed due to feed failure"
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

        assert placement.takeover_state == TakeoverState.FEED, "takeover should be for feed"
        assert placement.takeover_reason == TakeoverState.FEED, "takeover should have started at feed"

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

        assert placement.takeover_state is None, "should be cleared after abandoning"
        assert placement.takeover_reason is None, "reason should be cleared after abandoning"
        assert placement.state == PlacementState.FEED_FAILED, "should be marked as feed failed"
        assert is_err_type(placement.feed_result, FeedError), "should have a feed error"
        assert "operator" in placement.feed_result.error.message

    def test_ok_then_confirm(self, h: Helper, service: Service):
        # Expectation: Operator can confirm the feed after takeover, which should mark it as successfully fed.
        self.setup(h)

        placement = service.confirm_fed()

        assert placement.takeover_state is None, "should be cleared after confirming"
        assert placement.takeover_reason is None, "reason should be cleared after confirming"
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

        assert placement.takeover_state == TakeoverState.FEED, "should still be in feed takeover"
        assert placement.state == PlacementState.FED, "should be marked as fed"
        assert is_ok(placement.feed_result), "should have a successful feed result"
        assert placement.feed_count == 2, "should have been fed twice"


class TestPick:
    def test_ok(self, h: Helper):
        h.advance_until_finished()

        placement = h.r1
        assert placement.state == PlacementState.DONE
        assert placement.outcome == PlacementOutcome.PLACED
        assert placement.pick_count == 1
        assert placement.pick_timespan is not None
        assert is_ok(placement.pick_result)
        assert is_ok(placement.machine_pick_result)
        assert placement.operator_pick_result is None, (
            "should not have an operator pick result for a successful machine pick"
        )

        h.assert_completed()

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
        assert placement.failed_reason == PlacementState.PICK_FAILED, "should have failed due to pick failure"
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

        assert placement.takeover_state == TakeoverState.PICK, "takeover should be for pick"
        assert placement.takeover_reason == TakeoverState.PICK, "takeover should have started at pick"
        assert placement.operator_pick_result is None, "should not have an operator pick result yet"

    def test_ok_then_advance(self, h: Helper, service: Service):
        # Expectation: Attempting to advance after a takeover should raise an error.
        self.setup(h)
        with pytest.raises(InvalidStateError):
            service.advance()

    def test_ok_then_abandon(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can abandon the placement, which should mark it as pick failed.
        self.setup(h)

        placement = service.abandon_pick()

        assert placement.takeover_state is None, "should be cleared after abandoning"
        assert placement.takeover_reason is None, "reason should be cleared after abandoning"
        assert placement.state == PlacementState.PICK_FAILED, "should be marked as pick failed"
        assert is_err_type(placement.pick_result, PickError), "should have a pick error"
        assert "operator" in placement.pick_result.error.message

        h.advance_until_finished()
        assert placement.discard_count == 1, "should have been discarded upon abandoning pick"

    def test_ok_then_confirm(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can confirm the pick, which should mark it as successfully picked.
        self.setup(h)

        placement = service.confirm_picked()

        assert placement.takeover_state is None, "should be cleared after confirming"
        assert placement.takeover_reason is None, "reason should be cleared after confirming"
        assert placement.state == PlacementState.PICKED, "should be marked as picked"
        assert placement.picked_part is not None
        assert placement.picked_part.by == PickedBy.OPERATOR, "should be marked as operator picked"

    def test_fail_then_confirm(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can confirm the pick, even if it failed, which should mark it as
        # successfully picked.
        self.setup(h, ok=False)

        placement = service.confirm_picked()

        assert placement.takeover_state is None, "should be cleared after confirming"
        assert placement.takeover_reason is None, "reason should be cleared after confirming"
        assert placement.state == PlacementState.PICKED, "should be marked as picked"
        assert placement.picked_part is not None
        assert placement.picked_part.by == PickedBy.OPERATOR, "should be marked as operator picked"

    def test_ok_then_adjust_then_confirm(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can adjust the pick position, and confirming should mark it as
        # successfully picked with the updated position, and the updated position should be saved back to the feeder.
        self.setup(h)

        adjusted_position = Vec3(3, 4, 5)

        placement = service.adjust_pick_position(adjusted_position)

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

        assert placement.takeover_state == TakeoverState.PICK, "should still be in pick takeover"
        assert placement.state == PlacementState.PICKED, "should be marked as picked"
        assert is_ok(placement.pick_result), "should have a successful pick result"
        assert placement.picked_part is not None
        assert placement.picked_part.by == PickedBy.MACHINE, "should be marked as machine picked"

        assert placement.discard_count == 1, "should have been discarded when retrying a successful pick"

    def test_ok_then_retry_feed(self, h: Helper, service: Service):
        # Expectation: After takeover pick, the operator can retry feeding:
        # - The takeover state will move to feed, but the reason will stay pick
        # - The placement will be discarded
        # - Feeding will be retried
        # - If confirmed, the takeover state will move to pick, and picking will be retried.
        self.setup(h)

        placement = service.retry_feed()

        assert placement.takeover_state == TakeoverState.FEED, "should now be in feed takeover"
        assert placement.takeover_reason == TakeoverState.PICK, "reason should still be pick"
        assert placement.state == PlacementState.FED, "should be marked as fed"
        assert is_ok(placement.feed_result), "should have a successful feed result"
        assert placement.discard_count == 1, "should have been discarded when retrying feed"
        assert placement.feed_count == 2, "should now have been fed twice"

        placement = service.confirm_fed()

        assert placement.takeover_state == TakeoverState.PICK, "should now be back in pick takeover"
        assert placement.state == PlacementState.PICKED, "should be marked as picked, since pick should've been retried"
        assert placement.pick_count == 2, "should have been picked twice"

        placement = service.confirm_picked()

        assert placement.takeover_state is None, "should be cleared after confirming pick"
        assert placement.takeover_reason is None, "reason should be cleared after confirming pick"

    def test_ok_then_retry_feed_then_abandon(self, h: Helper, service: Service):
        # Like test_ok_then_retry_feed, but after retrying feed, the operator abandons instead of confirming, which
        # should mark it as feed failed.
        self.setup(h)

        placement = service.retry_feed()

        assert placement.takeover_state == TakeoverState.FEED, "should now be in feed takeover"

        placement = service.abandon_feed()

        assert placement.takeover_state is None, "should be cleared after abandoning"
        assert placement.takeover_reason is None, "reason should be cleared after abandoning"
        assert placement.state == PlacementState.FEED_FAILED, "should be marked as feed failed"

    def test_ok_then_discard_then_retry(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can explicitly discard the part and then retry picking.
        self.setup(h)

        placement = service.discard()

        assert placement.takeover_state == TakeoverState.PICK, "should still be in pick takeover"
        assert placement.state == PlacementState.DISCARDED, "should be discarded"
        assert placement.discard_count == 1, "should have been discarded"

        placement = service.retry_pick()

        assert placement.state == PlacementState.PICKED, "should be marked as picked"

    def test_ok_then_discard_then_confirm(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can explicitly discard the part and then confirm that the part was
        # picked, since the operator knows best. :)
        self.setup(h)

        placement = service.discard()

        assert placement.takeover_state == TakeoverState.PICK, "should still be in pick takeover"
        assert placement.state == PlacementState.DISCARDED, "should be discarded"

        placement = service.confirm_picked()

        assert placement.state == PlacementState.PICKED, "should be marked as picked"


class TestAlign:
    def test_ok(self, h: Helper):
        h.advance_until_finished()

        placement = h.r1
        assert placement.state == PlacementState.DONE
        assert placement.outcome == PlacementOutcome.PLACED
        assert placement.machine_align_count == 1
        assert placement.align_timespan is not None
        assert is_ok(placement.align_result)
        assert is_ok(placement.machine_align_result)
        assert placement.operator_align_result is None, (
            "should not have an operator align result for a successful machine align"
        )

        h.assert_completed()

    def test_fail_then_advance(self, h: Helper):
        # Expectation: After an align failure, advancing should discard and fail the placement.
        h.err_on_r1_align = True
        h.advance_until_finished()

        placement = h.r1
        assert placement.outcome == PlacementOutcome.FAILED, "should have marked R1 as failed"
        assert placement.failed_reason == PlacementState.ALIGN_FAILED, "should have failed due to align failure"
        assert placement.discard_count == 1, "should have been discarded, since it was picked"

        placement = h.u1
        assert placement.outcome == PlacementOutcome.PLACED, "should have still completed U1"

        h.assert_partially_completed()


class TestAlignTakeover:
    def setup(self, h: Helper, *, ok: bool = True):
        h.err_on_r1_align = not ok

        h.advance_until_r1_aligned()
        placement = h.service.takeover_align()

        assert placement.takeover_state == TakeoverState.ALIGN, "takeover should be for align"
        assert placement.takeover_reason == TakeoverState.ALIGN, "takeover should have started at align"

    def test_ok_then_advance(self, h: Helper, service: Service):
        # Expectation: Attempting to advance after a takeover should raise an error.
        self.setup(h)
        with pytest.raises(InvalidStateError):
            service.advance()

    def test_ok_then_abandon(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can abandon the placement, which should mark it as align failed.
        self.setup(h)

        placement = service.abandon_align()

        assert placement.takeover_state is None, "should be cleared after abandoning"
        assert placement.takeover_reason is None, "reason should be cleared after abandoning"
        assert placement.state == PlacementState.ALIGN_FAILED, "should be marked as align failed"
        assert is_err_type(placement.align_result, OperatorAlignError), "should have an align error"
        assert "operator" in placement.align_result.error.message

    def test_ok_then_confirm(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can confirm the alignment without changes, which should mark it as
        # successfully aligned, and should retain the original vision align result.
        self.setup(h)

        original_result = h.r1.align_result

        placement = service.confirm_aligned()

        assert placement.takeover_state is None, "should be cleared after confirming"
        assert placement.takeover_reason is None, "reason should be cleared after confirming"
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

        assert placement.takeover_state is None, "should be cleared after confirming"
        assert placement.takeover_reason is None, "reason should be cleared after confirming"
        assert placement.state == PlacementState.ALIGNED, "should be back in aligned state"
        assert is_ok(placement.align_result), "should have a successful align result"

        assert placement.aligned_part is not None
        assert placement.aligned_part.by == AlignedBy.OPERATOR, "should now be marked as aligned by operator"

        assert placement.machine_align_result is original_result, "should still be the original vision align result"

    def test_fail_then_retry_fail_then_confirm(self, h: Helper, service: Service):
        # Like the previous test, but also retries alignment and fails before manually confirming.
        self.setup(h, ok=False)

        original_result = h.r1.align_result
        assert is_err(original_result)

        placement = service.retry_align()
        assert placement.last_part_pose is not None
        assert is_err(placement.align_result)
        second_result = placement.align_result
        assert second_result is not original_result, (
            "should be a new align result after retrying align, even though they're both errors."
        )

        placement = service.confirm_aligned()

        assert placement.takeover_state is None, "should be cleared after confirming"
        assert placement.takeover_reason is None, "reason should be cleared after confirming"
        assert placement.state == PlacementState.ALIGNED, "should be back in aligned state"
        assert is_ok(placement.align_result), "should have a successful align result after confirming"
        assert placement.align_result.value.pose == placement.last_part_pose, (
            "align result pose should match the last part pose"
        )
        assert placement.align_result.value.by == AlignedBy.OPERATOR, "should be marked as aligned by operator"

    def test_ok_then_adjust_pose_then_confirm(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can adjust the alignment position/rotation, and confirming should
        # update the align result to reflect that the operator's changes, while preserving the vision result for
        # reference/reporting.
        self.setup(h)

        new_offset = Vec2(1, -2)
        new_rotation = Angle(degrees=15)

        placement = service.adjust_part_pose(
            offset=new_offset,
            rotation=new_rotation,
        )

        assert placement.part_pose is not None
        assert placement.part_pose != h.r1.last_part_pose, (
            "should be different from the initial takeover value after adjust"
        )
        assert placement.part_pose.offset_from_reference.xy == new_offset
        assert placement.part_pose.nozzle_rotation == new_rotation

        placement = service.confirm_aligned()

        assert placement.takeover_state is None
        assert placement.state == PlacementState.ALIGNED, "should be back in aligned state"
        assert placement.aligned_part is not None
        assert placement.aligned_part.by == AlignedBy.OPERATOR, "should now be marked as aligned by operator"
        assert placement.aligned_part.pose.offset_from_reference.xy == new_offset, "should have the adjusted offset"
        assert placement.aligned_part.pose.nozzle_rotation == new_rotation, "should have the adjusted rotation"

        assert placement.machine_align_result is not None, "should still have the vision align result"
        assert placement.machine_align_result is not placement.align_result

    def test_ok_then_adjust_pose_then_retry(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can adjust the alignment position/rotation, and then retry automatic alignment.
        # In this case, automatic alignment "forgets" the operator adjustments before retrying.
        # NOTE: It might be useful in the future to allow retrying alignment while keeping the operator adjustments
        # to initial position, but that would require a bit more plumbing through pnp.

        self.setup(h)

        new_offset = Vec2(3, 4)
        new_rotation = Angle(degrees=15)
        placement = service.adjust_part_pose(
            offset=new_offset,
            rotation=new_rotation,
        )

        adjusted_pose = placement.part_pose
        assert adjusted_pose is not None

        placement = service.retry_align()

        assert placement.takeover_state == TakeoverState.ALIGN, "should still be in align takeover"
        assert placement.state == PlacementState.ALIGNED, "should be back in aligned state"
        assert placement.aligned_part is not None
        assert placement.aligned_part.by == AlignedBy.MACHINE, "should now be marked as aligned automatically"
        assert placement.aligned_part.pose != adjusted_pose, "should have a different pose after retrying align"

    def test_ok_then_adjust_pose_then_confirm_then_takeover_again(self, h: Helper, service: Service):
        # This one is a bit more convoluted:
        # 1. Operator takes over align
        # 2. Operator adjusts the pose
        # 3. Operator confirms the pose
        # 4. Operator then takes over align *again*
        # The expectation is that the operator's adjustments from the first takeover should be retained.

        self.setup(h)

        new_offset = Vec2(3, 4)
        new_rotation = Angle(degrees=15)

        service.adjust_part_pose(
            offset=new_offset,
            rotation=new_rotation,
        )

        placement = service.confirm_aligned()

        # Check state after first confirm, making sure everything is consistent with the operator adjustments
        assert is_ok(placement.operator_align_result)
        assert placement.align_result is placement.operator_align_result
        assert placement.aligned_part is not None
        assert placement.aligned_part is placement.operator_align_result.value
        assert placement.part_pose is placement.operator_align_result.value.pose

        post_confirm_aligned_part = placement.aligned_part

        # Update the machine stub to return the correct pose, since the service will use `machine.get_part_pose()`,
        # and the real machine would have moved the nozzle to the adjusted position.
        pstub.method(h.machine.get_part_pose).return_value = post_confirm_aligned_part.pose

        # Now take over align again
        placement = service.takeover_align()

        assert placement.part_pose is not None
        assert placement.part_pose == post_confirm_aligned_part.pose, (
            "should retain the operator-adjusted pose after taking over align again"
        )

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
        assert placement.detection_options.size == 42, "should have updated detection options"
        assert placement.detection_options.light_sensitivity == 3.14, "should have updated detection options"

        part = h.r1.part
        assert part.light_sensitivity != 3.14, "should not have modified the job part's detection options yet"
        assert part.size != (42, 42)

        placement = service.retry_align()

        assert placement.takeover_state == TakeoverState.ALIGN, "should still be in align takeover"
        assert placement.state == PlacementState.ALIGNED, "should now be aligned"
        assert is_ok(placement.align_result), "should have a successful align result"

        assert placement.aligned_part is not None
        assert placement.aligned_part.by == AlignedBy.MACHINE, "should be marked as automatically aligned"
        assert isinstance(placement.aligned_part, MachineAlignedPart)

        used_options = placement.aligned_part.detection_options
        assert used_options is not None
        assert used_options.size == 42, "should have used the updated detection options"
        assert used_options.light_sensitivity == 3.14

        placement = service.confirm_aligned()

        assert placement.detection_options.size == 42, "should have retained updated detection options"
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

        assert placement.takeover_state == TakeoverState.ALIGN, "should still be in align takeover"
        assert placement.state == PlacementState.ALIGN_FAILED, "should still be in align failed state"
        assert is_err(placement.align_result), "should have an align error"

        part = h.r1.part
        assert part.light_sensitivity != 3.14, "should not have modified the job part's detection options yet"
        assert part.size != (42, 42)

    def test_retry_feed(self, h: Helper, service: Service):
        # Expectation: After align takeover, the operator can retry feeding.
        # 1. The placement should be discarded
        # 2. Feeding should be retried
        # 3. The placement should be in feed takeover, with align as the reason.
        # 4. Once feed is confirmed, the placement should move to pick takeover.
        # 5. Once pick is confirmed, the placement should move back to align takeover.
        self.setup(h)

        placement = service.retry_feed()

        assert placement.takeover_state == TakeoverState.FEED, "should now be in feed takeover"
        assert placement.takeover_reason == TakeoverState.ALIGN, "reason should still be align"
        assert placement.state == PlacementState.FED, "should be marked as fed"
        assert placement.discard_count == 1, "should have been discarded before retrying feed"

        placement = service.confirm_fed()

        assert placement.takeover_state == TakeoverState.PICK, "should now be in pick takeover"
        assert placement.state == PlacementState.PICKED, "should be marked as picked, since pick should've been retried"
        assert placement.pick_count == 2, "should have been picked twice"

        placement = service.confirm_picked()

        assert placement.takeover_state == TakeoverState.ALIGN, "should now be back in align takeover"
        assert placement.state == PlacementState.ALIGNED, "should be back in aligned state"
        assert placement.machine_align_count == 2, "should have been aligned twice"

        placement = service.confirm_aligned()

        assert placement.takeover_state is None, "should be cleared after confirming align"
        assert placement.takeover_reason is None, "should be cleared after confirming align"
        assert placement.state == PlacementState.ALIGNED, "should be marked as aligned"

    def test_retry_pick(self, h: Helper, service: Service):
        # Expectation: After takeover, the operator can retry picking.
        # Similar to test_retry_feed, but just retries from the picking phase.
        self.setup(h)

        placement = service.retry_pick()

        assert placement.takeover_state == TakeoverState.PICK, "should now be in pick takeover"
        assert placement.takeover_reason == TakeoverState.ALIGN, "reason should still be align"
        assert placement.state == PlacementState.PICKED, "should be marked as picked"
        assert placement.discard_count == 1, "should have been discarded before retrying pick"

        placement = service.confirm_picked()

        assert placement.takeover_state == TakeoverState.ALIGN, "should now be back in align takeover"
        assert placement.state == PlacementState.ALIGNED, "should be back in aligned state"
        assert placement.machine_align_count == 2, "should have been aligned twice"

        placement = service.confirm_aligned()

        assert placement.takeover_state is None, "should be cleared after confirming align"
        assert placement.takeover_reason is None, "should be cleared after confirming align"
        assert placement.state == PlacementState.ALIGNED, "should be marked as aligned"


class TestCancelPlacement:
    def check(self, h: Helper):
        h.advance_until_finished()

        # R1 should be cancelled
        assert h.r1.outcome == PlacementOutcome.CANCELLED
        assert h.r1.state == PlacementState.DONE
        assert h.r1.timespan is not None
        assert h.r1.timespan.finished_ms is not None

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

        self.check(h)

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

        self.check(h)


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
        assert board.timespan is not None
        assert board.timespan.finished_ms is not None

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
        assert placement.timespan is None

        assert h.flight.last_action == (LastActionType.SKIPPED_PLACEMENT, "ring-light", "U1")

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
        assert board.timespan is None

        # all placements should be skipped
        assert h.d1.outcome == PlacementOutcome.SKIPPED
        assert h.r1.outcome == PlacementOutcome.SKIPPED
        assert h.u1.outcome == PlacementOutcome.SKIPPED

        # The last action should have been updated.
        assert h.flight.last_action == (LastActionType.SKIPPED_BOARD, "ring-light")


class TestResetPlacement:
    def test_before_board_and_flight_is_done(self, h: Helper, service: Service):
        # Expectation: The operator should be able to reset a completed placement before the board and flight is done,
        # and it should then be the next placement to be worked on.
        h.advance_until_r1_placed()

        # D1 is the first placement, so it should be done by the time R1 is started.
        placement = service.reset_placement("ring-light", "D1")
        assert placement.state == PlacementState.NOT_STARTED
        assert placement.outcome is None
        assert placement.timespan is None

        # Advancing should wrap up R1, and move back to D1
        assert h.advance() == (LastActionType.FINISHED_PLACEMENT, "ring-light", "R1")
        assert h.advance() == (LastActionType.STARTED_PLACEMENT, "ring-light", "D1")

        h.advance_until_finished()
        h.assert_completed()

    def test_after_board_is_done(self, h: Helper, service: Service):
        # Expectation: The operator can reset a completed placement even after the board is done, and it should mark
        # the board as not done again, and make the reset placement the next one to work on.
        h.advance_until((LastActionType.FINISHED_BOARD, "ring-light"))
        assert h.flight.state == State.IN_PROGRESS
        assert h.flight.current_board is None
        board = h.ring_light
        assert board.state == BoardState.DONE

        placement = service.reset_placement("ring-light", "D1")
        assert placement.state == PlacementState.NOT_STARTED

        assert board.state == BoardState.NOT_STARTED, (
            "resetting the placement on a completed board should mark the board as not completed"
        )
        assert board.timespan is not None, "resetting the placement should not reset the board's start time"
        assert board.timespan.finished_ms is None, "resetting the placement should have cleared the board's finish time"

        assert h.advance() == (LastActionType.STARTED_BOARD, "ring-light"), "should restart the board"
        assert h.advance() == (LastActionType.STARTED_PLACEMENT, "ring-light", "D1"), "should start the reset placement"

        h.advance_until_finished()
        h.assert_completed()

    def test_after_flight_is_done(self, h: Helper, service: Service):
        # Expectation: The operator can reset a completed placement even after the flight is done, which should
        # move flight back into the in-progress state, and make the reset placement the next one to work on.

        h.advance_until_finished()

        placement = service.reset_placement("ring-light", "D1")
        assert placement.state == PlacementState.NOT_STARTED

        assert h.flight.state == State.IN_PROGRESS

        assert h.flight.current_board is h.ring_light, "current board should be the one with the reset placement"

        assert h.advance() == (LastActionType.STARTED_BOARD, "ring-light"), "should restart the board"
        assert h.advance() == (LastActionType.STARTED_PLACEMENT, "ring-light", "D1"), "should start the reset placement"

        h.advance_until_finished()
        h.assert_completed()


class TestResetBoard:
    # TODO: Test against a job with multiple boards to check ordering after reset.

    def test_after_board_is_done(self, h: Helper, service: Service):
        # Expectation: The operator should be able to reset a completed board, which should mark all placements on the
        # board as not started, and make it the current board again.
        h.advance_until((LastActionType.FINISHED_BOARD, "ring-light"))

        board = service.reset_board("ring-light")
        assert board.state == BoardState.NOT_STARTED

        assert all(not p.is_done for p in board.placements.values()), (
            "all placements on the board should be reset to not done"
        )

        assert h.advance() == (LastActionType.STARTED_BOARD, "ring-light"), "should restart the board"
        assert h.advance() == (LastActionType.STARTED_PLACEMENT, "ring-light", "D1"), (
            "should start the first placement on the reset board"
        )

        h.advance_until_finished()
        h.assert_completed()

    def test_after_flight_is_done(self, h: Helper, service: Service):
        # Expectation: The operator should be able to reset a completed board even after the flight is done, which should
        # move flight back into the in-progress state, and make the reset board the current one again.

        h.advance_until_finished()
        h.assert_completed()

        board = service.reset_board("ring-light")
        assert board.state == BoardState.NOT_STARTED

        assert h.flight.state == State.IN_PROGRESS

        assert h.advance() == (LastActionType.STARTED_BOARD, "ring-light"), "should restart the board"
        assert h.advance() == (LastActionType.STARTED_PLACEMENT, "ring-light", "D1"), (
            "should start the first placement on the reset board"
        )

        h.advance_until_finished()
        h.assert_completed()
