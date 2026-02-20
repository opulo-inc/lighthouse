# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.result import Err, Ok, is_ok
from glimmer.common.statemachine import InvalidStateError
from glimmer.dogfood.app import feeders
from glimmer.dogfood.app.job.models import Job
from glimmer.pnp.placement_pose import PlacementPose

from .board import Board, BoardOutcome, BoardState
from .flight import Flight, Outcome, State
from .last_action import LastAction, LastActionType
from .placement import (
    DISCARDABLE_STATES,
    AlignedBy,
    ConfirmAlignedResult,
    ConfirmPickedResult,
    DetectionOptions,
    FailedReason,
    FeedError,
    FeedFailedReason,
    MachineAlignResult,
    OperatorAlignedPart,
    OperatorAlignError,
    PartPose,
    PickedBy,
    PickedPart,
    PickError,
    PickFailedReason,
    PickResult,
    Placement,
    PlacementOutcome,
    PlacementState,
    StartPickingResult,
    TakeoverState,
    TargetPartPose,
)

#
# Flight
#


def start_flight(flight: Flight):
    flight.state = flight.state.transition(State.NOT_STARTED, State.IN_PROGRESS)
    flight.last_action = LastAction(type=LastActionType.STARTED_FLIGHT)


def cancel_flight(flight: Flight) -> bool:
    if flight.is_done:
        return False

    flight.state = State.DONE
    flight.outcome = Outcome.CANCELLED
    flight.last_action = LastAction(type=LastActionType.CANCELLED_FLIGHT)

    for board in flight.boards.values():
        cancel_or_skip_board(flight, board)

    return True


# TODO: Is this needed now?
def finish_flight(flight: Flight):
    flight.state = flight.state.transition(
        State.IN_PROGRESS,
        State.DONE,
        (flight.is_all_boards_done, "all boards must be done to finish flight"),
    )

    flight.outcome = (
        Outcome.COMPLETED
        if all(board.outcome == BoardOutcome.COMPLETED for board in flight.boards.values())
        else Outcome.PARTIALLY_COMPLETED
    )
    flight.last_action = LastAction(type=LastActionType.FINISHED_FLIGHT)


#
# Board
#


def start_board(flight: Flight):
    board = flight.expect_current_board

    board.state = board.state.transition(
        BoardState.NOT_STARTED,
        BoardState.IN_PROGRESS,
    )

    flight.last_action = LastAction(
        type=LastActionType.STARTED_BOARD,
        board=board.name,
    )


def finish_board(flight: Flight):
    board = flight.expect_current_board
    board.state = board.state.transition(
        BoardState.IN_PROGRESS,
        BoardState.DONE,
        (board.is_all_placements_done, "all placements must be done to complete board"),
    )

    board.outcome = (
        BoardOutcome.COMPLETED
        if all(placement.was_placed for placement in board.placements.values())
        else BoardOutcome.PARTIALLY_COMPLETED
    )

    flight.last_action = LastAction(
        type=LastActionType.FINISHED_BOARD,
        board=board.name,
    )


def cancel_or_skip_board(flight: Flight, board: Board) -> bool:
    if board.is_skippable:
        skip_board(flight, board)
        return True
    if board.is_cancellable:
        cancel_board(flight)
        return True
    return False


def skip_board(flight: Flight, board: Board):
    if not board.is_skippable:
        msg = "can not skip a board that is already in progress or done"
        raise InvalidStateError(msg)

    for placement in board.placements.values():
        skip_placement(flight, placement)

    board.state = BoardState.DONE
    board.outcome = BoardOutcome.SKIPPED

    flight.last_action = LastAction(
        type=LastActionType.SKIPPED_BOARD,
        board=board.name,
    )


def cancel_board(flight: Flight):
    board = flight.expect_current_board

    if not board.is_cancellable:
        msg = "can not cancel a board that is not in progress"
        raise InvalidStateError(msg)

    if any(placement.is_cancellable for placement in board.placements.values()):
        msg = "can not cancel board with in-progress placements"
        raise InvalidStateError(msg)

    for placement in board.placements.values():
        if placement.is_skippable:
            skip_placement(flight, placement)
            continue

    board.state = BoardState.DONE
    board.outcome = BoardOutcome.CANCELLED

    flight.last_action = LastAction(
        type=LastActionType.CANCELLED_BOARD,
        board=board.name,
    )


def reset_board(flight: Flight, board: Board):
    board.state = board.state.transition(BoardState.DONE, BoardState.NOT_STARTED)
    board.outcome = None

    for placement in board.placements.values():
        reset_placement(flight, placement)

    if flight.state == State.DONE:
        flight.state = State.IN_PROGRESS
        flight.outcome = None

    flight.last_action = LastAction(
        type=LastActionType.RESET_BOARD,
        board=board.name,
    )


# TODO: This could be eliminated with a "domain service"
def handle_placement_reset(flight: Flight, board: Board):
    # If this is marked as done and one of our placements was reset, we need to soft-reset the board as well -
    # move it back to not_started and clear the outcome, but leave other placement states as-is.
    if not board.is_done:
        return

    if all(p.is_done for p in board.placements.values()):
        # If all placements are still done, we can stay done.
        return

    board.state = BoardState.NOT_STARTED
    board.outcome = None


#
# Placement
#


def _set_last_action(flight: Flight, placement: Placement, action_type: LastActionType):
    flight.last_action = LastAction(
        type=action_type,
        board=placement.board.name,
        placement=placement.name,
    )


def start_placement(flight: Flight):
    placement = flight.expect_current_placement

    placement.state = placement.state.transition(
        PlacementState.NOT_STARTED,
        PlacementState.STARTED,
    )

    placement.outcome = None

    _set_last_action(
        flight,
        placement,
        LastActionType.STARTED_PLACEMENT,
    )


def cancel_placement(flight: Flight):
    """An operator-initiated action for cancelling a placement that is *in-progress*.

    Use `skip()` for cancelling placements that have not yet started."""
    placement = flight.expect_current_placement

    if not placement.is_cancellable:
        msg = f"can not cancel a placement {placement.name}, it is not in progress, but is in state {placement.state.value}"
        raise InvalidStateError(msg)

    placement.state = PlacementState.DONE
    placement.outcome = PlacementOutcome.CANCELLED

    _set_last_action(
        flight,
        placement,
        LastActionType.CANCELLED_PLACEMENT,
    )


def skip_placement(flight: Flight, placement: Placement):
    if not placement.is_skippable:
        msg = f"can not skip a placement {placement.name}, it is already in progress or done"
        raise InvalidStateError(msg)

    placement.state = PlacementState.DONE
    placement.outcome = PlacementOutcome.SKIPPED

    _set_last_action(
        flight,
        placement,
        LastActionType.SKIPPED_PLACEMENT,
    )


def cancel_or_skip_placement(flight: Flight, placement: Placement) -> bool:
    if placement.is_skippable:
        skip_placement(flight, placement)
        return True
    if placement.is_cancellable:
        cancel_placement(flight)
        return True
    return False


def fail_placement(flight: Flight, reason: FailedReason):
    """Fail is a called by `advance()` to mark the placement as failed during automatic operation."""
    placement = flight.expect_current_placement

    placement.state = placement.state.transition(
        ...,
        PlacementState.DONE,
        (not placement.is_done, "can not mark already done placement as failed"),
    )

    placement.outcome = PlacementOutcome.FAILED
    placement.failed_reason = reason

    _set_last_action(
        flight,
        placement,
        LastActionType.FAILED_PLACEMENT,
    )


def finish_placement(flight: Flight):
    placement = flight.expect_current_placement

    placement.state = placement.state.transition(
        PlacementState.PLACED,
        PlacementState.DONE,
    )

    placement.outcome = PlacementOutcome.PLACED

    _set_last_action(
        flight,
        placement,
        LastActionType.FINISHED_PLACEMENT,
    )


def reset_placement(flight: Flight, placement: Placement):
    """Reset the placement to its initial state, allowing it to be started again."""
    placement.state = placement.state.transition(PlacementState.DONE, PlacementState.NOT_STARTED)
    placement.reset_count += 1
    placement.outcome = None
    placement.failed_reason = None
    placement.clear_takeover()
    placement.clear_feed()
    placement.clear_pick(clear_pick_position=True)
    placement.clear_align()

    board = placement.board

    if board.is_done:
        board.state = BoardState.NOT_STARTED
        board.outcome = None

    if flight.is_done:
        flight.state = State.IN_PROGRESS
        flight.outcome = None

    _set_last_action(
        flight,
        placement,
        LastActionType.RESET_PLACEMENT,
    )


def _enter_takeover(placement: Placement, state: TakeoverState):
    placement.takeover_state = state
    if placement.takeover_reason is None:
        placement.takeover_reason = state

    # TODO: LastAction for takeover?


def _advance_takeover(placement: Placement) -> TakeoverState | None:
    """Advance the takeover to the next state, returning the new takeover state, or None if there are no more states to advance to."""
    match placement.takeover_state, placement.takeover_reason:
        case TakeoverState.FEED, TakeoverState.FEED:
            placement.clear_takeover()
        case TakeoverState.FEED, _:
            placement.takeover_state = TakeoverState.PICK
        case TakeoverState.PICK, TakeoverState.PICK:
            placement.clear_takeover()
        case TakeoverState.PICK, _:
            placement.takeover_state = TakeoverState.ALIGN
        case TakeoverState.ALIGN, TakeoverState.ALIGN:
            placement.clear_takeover()
        case _, _:
            placement.clear_takeover()
    return placement.takeover_state


#
# Feeding
#


# TODO: Eventually this should accept more feeder information, like the feeder type and it's position.
def start_feeding(flight: Flight, feeder_name: str):
    placement = flight.expect_current_placement

    placement.state = placement.state.transition(
        (
            PlacementState.STARTED,
            PlacementState.FEED_FAILED,
            PlacementState.FED,
            PlacementState.PICK_FAILED,
            PlacementState.DISCARDED,
        ),
        PlacementState.FEEDING,
    )

    placement.clear_align()

    # NOTE: Clear the adjusted pick position as well, since a new feeder with a different position may be used.
    placement.clear_pick(clear_pick_position=True)
    placement.clear_feed()

    placement.feeder_name = feeder_name

    # TODO: Possibly add last action types for started feeding/picking/aligning/placing.
    # _set_last_action(
    #     flight,
    #     placement,
    #     LastActionType.STARTED_FEEDING,
    # )


# TODO: Should this take our own FeedResult instead of feeders.FeedResult?
def finish_feeding(flight: Flight, result: feeders.FeedResult) -> bool:
    placement = flight.expect_current_placement

    placement.state.assert_in(PlacementState.FEEDING)

    placement.feed_count += 1

    _set_last_action(
        flight,
        placement,
        LastActionType.FED_PLACEMENT,
    )

    match result:
        case Ok(fed_part):
            placement.machine_feed_result = Ok(fed_part)
            placement.state = PlacementState.FED
            return True

        case Err(error):
            placement.machine_feed_result = Err(
                FeedError(
                    message="feeder error",
                    reason=FeedFailedReason.FEEDER,
                    error=error,
                )
            )
            placement.state = PlacementState.FEED_FAILED
            return False


def start_retry_feed(flight: Flight) -> bool:
    placement = flight.expect_current_placement

    if placement.takeover_state:
        _enter_takeover(placement, TakeoverState.FEED)

    return placement.is_discardable


def takeover_feed(flight: Flight):
    placement = flight.expect_current_placement

    placement.state.assert_in(
        PlacementState.FEEDING,
        PlacementState.FED,
        PlacementState.FEED_FAILED,
        PlacementState.DISCARDING,
        PlacementState.DISCARDED,
    )

    placement.operator_feed_result = None

    _enter_takeover(placement, TakeoverState.FEED)


def confirm_fed(flight: Flight) -> bool:
    placement = flight.expect_current_placement

    # TODO: Unlike other confirm methods, feed requires a successful fed part to be set to confirm, since there
    # is otherwise no way for us to know the pick position. If we have the service resolve both feeder name *and*
    # expected pick position before calling start_feeding, we can allow confirm without a successful fed part here.
    placement.expect_takeover_feed()
    placement.state = placement.state.transition(
        ...,
        PlacementState.FED,
        (
            (placement.fed_part is not None, "fed part must set to confirm feed"),
            (is_ok(placement.feed_result), "must have successful feed to confirm"),
        ),
    )

    placement.operator_feed_result = placement.feed_result

    # TODO: Last action for confirming feed?

    return _advance_takeover(placement) == TakeoverState.PICK


def abandon_feed(flight: Flight):
    placement = flight.expect_current_placement

    placement.expect_takeover_feed()

    placement.state = placement.state.transition(
        ...,
        PlacementState.FEED_FAILED,
    )

    placement.operator_feed_result = Err(
        FeedError(
            message="abandoned by operator",
            reason=FeedFailedReason.OPERATOR,
        )
    )

    placement.clear_takeover()

    # TODO: Last action for abandoning feed?


#
# Picking
#


def start_picking(flight: Flight) -> StartPickingResult:
    placement = flight.expect_current_placement

    placement.state = placement.state.transition(
        (
            PlacementState.FED,
            PlacementState.PICKED,
            PlacementState.PICK_FAILED,
            PlacementState.DISCARDED,
        ),
        PlacementState.PICKING,
    )

    placement.clear_align()
    # NOTE: Keep adjusted pick position here, so the operator can adjust the position before retrying automatic pick.
    placement.clear_pick(clear_pick_position=False)

    assert placement.fed_part is not None
    assert placement.pick_position is not None

    return StartPickingResult(
        part=placement.part,
        fed_part=placement.fed_part,
        pick_position=placement.pick_position,
    )


def finish_picking(flight: Flight, result: PickResult) -> bool:
    placement = flight.expect_current_placement

    placement.state.assert_in(PlacementState.PICKING)

    placement.machine_pick_result = result
    placement.pick_count += 1

    _set_last_action(
        flight,
        placement,
        LastActionType.PICKED_PLACEMENT,
    )

    match result:
        case Ok():
            placement.state = PlacementState.PICKED
            return True

        case Err():
            placement.state = PlacementState.PICK_FAILED
            return False


def start_retry_pick(flight: Flight) -> bool:
    placement = flight.expect_current_placement

    if placement.takeover_state:
        _enter_takeover(placement, TakeoverState.PICK)

    return placement.is_discardable


def takeover_pick(flight: Flight):
    placement = flight.expect_current_placement

    placement.state.assert_in(
        PlacementState.PICKING,
        PlacementState.PICKED,
        PlacementState.PICK_FAILED,
    )

    placement.operator_pick_result = None

    _enter_takeover(placement, TakeoverState.PICK)


def adjust_pick_position(flight: Flight, position: Vec3):
    placement = flight.expect_current_placement

    placement.expect_takeover_pick()
    placement.state.assert_in(PlacementState.PICKED, PlacementState.PICK_FAILED)

    placement.adjusted_pick_position = position


def confirm_picked(flight: Flight) -> ConfirmPickedResult:
    placement = flight.expect_current_placement

    placement.expect_takeover_pick()
    assert placement.feeder_name is not None

    placement.state = placement.state.transition(
        ...,
        PlacementState.PICKED,
    )

    placement.operator_pick_result = Ok(
        PickedPart(
            by=PickedBy.OPERATOR,
            position=placement.pick_position,
        )
    )

    continue_to_align = _advance_takeover(placement) == TakeoverState.ALIGN

    return ConfirmPickedResult(
        continue_to_align=continue_to_align,
        feeder_name=placement.feeder_name,
        updated_pick_position=placement.adjusted_pick_position,
    )


def apply_confirm_picked_job_updates(result: ConfirmPickedResult, job: Job) -> bool:
    if not result.has_job_updates:
        return False

    if (position := result.updated_pick_position) is None:
        return False

    feeder = job.feeders[result.feeder_name]
    feeder.pick_position = position

    return True


def abandon_pick(flight: Flight):
    placement = flight.expect_current_placement

    placement.state = placement.state.transition(
        ...,
        PlacementState.PICK_FAILED,
    )

    placement.operator_pick_result = Err(
        PickError(
            message="abandoned by operator",
            reason=PickFailedReason.OPERATOR,
        )
    )

    placement.clear_takeover()


#
# Aligning
#


def start_machine_aligning(flight: Flight) -> tuple[TargetPartPose, DetectionOptions]:
    placement = flight.expect_current_placement

    placement.state = placement.state.transition(
        (
            PlacementState.PICKED,
            PlacementState.ALIGN_FAILED,
            PlacementState.ALIGNED,
        ),
        PlacementState.ALIGNING,
    )

    placement.clear_align()

    return placement.target_part_pose, placement.detection_options


def finish_machine_aligning(flight: Flight, result: MachineAlignResult) -> bool:
    placement = flight.expect_current_placement

    placement.state.assert_in(PlacementState.ALIGNING)

    placement.machine_align_result = result
    placement.machine_align_count += 1
    placement.adjusted_part_pose = None

    _set_last_action(flight, placement, LastActionType.ALIGNED_PLACEMENT)

    match result:
        case Ok(value):
            placement.last_part_pose = value.pose
            placement.state = PlacementState.ALIGNED
            return True

        case Err(err):
            placement.last_part_pose = err.pose
            placement.state = PlacementState.ALIGN_FAILED
            return False


def takeover_align(flight: Flight, initial_pose: PartPose):
    placement = flight.expect_current_placement

    placement.state.assert_in(
        PlacementState.ALIGNING,
        PlacementState.ALIGNED,
        PlacementState.ALIGN_FAILED,
    )

    placement.last_part_pose = initial_pose

    if placement.machine_aligned_part is None or initial_pose != placement.machine_aligned_part.pose:
        placement.adjusted_part_pose = initial_pose

    _enter_takeover(placement, TakeoverState.ALIGN)


def adjust_detection_options(flight: Flight, options: DetectionOptions):
    placement = flight.expect_current_placement
    placement.expect_takeover_align()
    placement.adjusted_detection_options = options


def adjust_part_pose(flight: Flight, pose: PartPose):
    placement = flight.expect_current_placement
    placement.expect_takeover_align()
    placement.adjusted_part_pose = pose


def confirm_aligned(flight: Flight) -> ConfirmAlignedResult:
    placement = flight.expect_current_placement

    placement.expect_takeover_align()

    # If the operator hasn't modified the pose and there is a valid machine align result, use that.
    if placement.adjusted_part_pose is None and (aligned_part := placement.machine_aligned_part) is not None:
        confirmed = aligned_part
    # Otherwise, derive an operator-aligned part using either the operator-adjusted pose or the pose at takeover.
    elif (pose := placement.part_pose) is not None:
        confirmed = OperatorAlignedPart(pose=pose)
    else:
        confirmed = None

    placement.state = placement.state.transition(
        ...,
        PlacementState.ALIGNED,
        (confirmed is not None, "unexpectedly have no pose to confirm aligned"),
    )
    assert confirmed is not None

    placement.operator_align_result = Ok(confirmed)

    # Clear this, since the adjusted aligned part is now reflected in the operator align result.
    placement.adjusted_part_pose = None

    _set_last_action(
        flight,
        placement,
        LastActionType.ALIGNED_PLACEMENT,
    )

    _advance_takeover(placement)

    if confirmed.by == AlignedBy.MACHINE:
        modified_options = placement.adjusted_detection_options
    else:
        modified_options = None

    result = ConfirmAlignedResult(
        part=placement.part,
        updated_detection_options=modified_options,
    )

    return result


def apply_confirm_aligned_job_updates(result: ConfirmAlignedResult, job: Job) -> bool:
    if not result.has_job_updates:
        return False

    if (options := result.updated_detection_options) is None:
        return False

    part = job.parts[result.part.name]
    part.size = Vec2(options.diameter, options.diameter)
    part.light_sensitivity = options.light_sensitivity

    return True


def abandon_align(flight: Flight):
    placement = flight.expect_current_placement

    placement.state = placement.state.transition(
        ...,
        PlacementState.ALIGN_FAILED,
    )

    placement.operator_align_result = Err(OperatorAlignError())

    placement.clear_takeover()


#
# Placing
#


def start_placing(flight: Flight) -> tuple[PartPose, PlacementPose]:
    placement = flight.expect_current_placement

    placement.state = placement.state.transition(
        (PlacementState.ALIGNED,),
        PlacementState.PLACING,
    )

    assert placement.part_pose is not None

    return placement.part_pose, placement.job.pose


def finish_placing(flight: Flight):
    placement = flight.expect_current_placement

    placement.state = placement.state.transition(
        PlacementState.PLACING,
        PlacementState.PLACED,
    )

    _set_last_action(
        flight,
        placement,
        LastActionType.PLACED_PLACEMENT,
    )


#
# Discarding
#


def start_discarding(flight: Flight, reason: FailedReason | None = None):
    placement = flight.expect_current_placement

    placement.state = placement.state.transition(
        DISCARDABLE_STATES,
        PlacementState.DISCARDING,
    )

    if reason is not None:
        placement.failed_reason = reason

    return placement.part


def finish_discarding(flight: Flight):
    placement = flight.expect_current_placement

    placement.state = placement.state.transition(
        PlacementState.DISCARDING,
        PlacementState.DISCARDED,
    )

    placement.discard_count += 1

    _set_last_action(
        flight,
        placement,
        LastActionType.DISCARDED_PLACEMENT,
    )
