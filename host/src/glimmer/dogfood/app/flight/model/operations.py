# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.result import Err, Ok, Result, is_ok
from glimmer.common.statemachine import InvalidStateError
from glimmer.dogfood.app import feeders
from glimmer.dogfood.app.feeders import FeedInfo, NoFeederError
from glimmer.dogfood.app.job import Feeder, Job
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
    TakeoverState,
    TargetPartPose,
)
from .timespan import Timespan

#
# NOTE: Quirks, weirdness, and cursed knowledge:
#
# - Reset as well as the retry and takeover flows explicitly lose historical information. Specifically, if you do
#   something like retry align, the previous align result and all associated state is lost. This is mostly true of any
#   path through the state machine that doesn't follow the happy path. This is a conscious choice to avoid adding
#   complexity to the model here, and overall the reporting infrastructure should be relied on to provide those
#   bits of information when needed.
# - TODO: Timespans run into edge cases with reset operations. When resetting a placement, the entire span is reset and
#   we forget about the original span. The historical span information should be accessible via the report, but won't be
#   easily visible to the operator. Boards and flight are different, they preserve the start time because we don't
#   want to lose that information if a single placement is reset long after the board/flight was started, but this means
#   that the timespan can look like it has been running for much longer than it actually has. We could have a timespan
#   container that can hold multiple timespans and can provide an overall duration, but that does add complexity
#   that may not be worth it.
#


def _finish_timespan(timespan: Timespan | None) -> Timespan | None:
    return timespan.with_end() if timespan is not None else None


#
# Flight
#


def start_flight(flight: Flight):
    flight.state = flight.state.transition(State.NOT_STARTED, State.IN_PROGRESS)
    flight.last_action = LastAction(type=LastActionType.STARTED_FLIGHT)
    flight.timespan = Timespan()


def cancel_flight(flight: Flight) -> bool:
    if flight.is_done:
        return False

    for board in flight.boards.values():
        cancel_or_skip_board(flight, board)

    flight.state = State.DONE
    flight.outcome = Outcome.CANCELLED
    flight.timespan = _finish_timespan(flight.timespan)
    flight.last_action = LastAction(type=LastActionType.CANCELLED_FLIGHT)

    return True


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
    flight.timespan = _finish_timespan(flight.timespan)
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

    board.timespan = Timespan()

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

    board.timespan = _finish_timespan(board.timespan)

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
    board.timespan = _finish_timespan(board.timespan)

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
    board.timespan = _finish_timespan(board.timespan)

    flight.last_action = LastAction(
        type=LastActionType.CANCELLED_BOARD,
        board=board.name,
    )


def reset_board(flight: Flight, board: Board):
    """Resets the board and its placements, and returns flight to in_progress if it was done."""
    board.state = board.state.transition(BoardState.DONE, BoardState.NOT_STARTED)

    for placement in board.placements.values():
        reset_placement(flight, placement)

    _restart_board_and_flight(flight, board)

    flight.last_action = LastAction(
        type=LastActionType.RESET_BOARD,
        board=board.name,
    )


def _restart_board_and_flight(flight: Flight, board: Board):
    if board.is_done:
        board.state = BoardState.NOT_STARTED

    board.outcome = None
    # NOTE: We preserve the start time on the board timespan instead of resetting it.
    board.timespan = board.timespan.without_end() if board.timespan is not None else None

    if flight.is_done:
        flight.state = State.IN_PROGRESS
        flight.outcome = None
        # NOTE: We preserve the start time on the flight timespan instead of resetting it.
        flight.timespan = flight.timespan.without_end() if flight.timespan is not None else None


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
    placement.timespan = Timespan()

    _set_last_action(
        flight,
        placement,
        LastActionType.STARTED_PLACEMENT,
    )


def cancel_placement(flight: Flight):
    """An operator-initiated action for cancelling a placement that is *in-progress*.

    Use `skip()` for cancelling placements that have not yet started.
    """

    placement = flight.expect_current_placement

    if not placement.is_cancellable:
        msg = f"can not cancel a placement {placement.name}, it is not in progress, but is in state {placement.state.value}"
        raise InvalidStateError(msg)

    placement.state = PlacementState.DONE
    placement.outcome = PlacementOutcome.CANCELLED
    placement.timespan = _finish_timespan(placement.timespan)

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
    placement.timespan = _finish_timespan(placement.timespan)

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


def fail_placement(flight: Flight, reason: FailedReason | None):
    """Fail is typically called by `advance()` to mark the placement as failed during automatic operation."""
    placement = flight.expect_current_placement

    placement.state = placement.state.transition(
        ...,
        PlacementState.DONE,
        (not placement.is_done, "can not mark already done placement as failed"),
    )

    placement.outcome = PlacementOutcome.FAILED
    placement.failed_reason = reason
    placement.timespan = _finish_timespan(placement.timespan)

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

    placement.timespan = _finish_timespan(placement.timespan)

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
    placement.clear_takeover()
    placement.clear_feed()
    placement.clear_pick(clear_pick_position=True)
    placement.clear_align()
    placement.timespan = None

    _restart_board_and_flight(flight, placement.board)

    _set_last_action(
        flight,
        placement,
        LastActionType.RESET_PLACEMENT,
    )


def _enter_takeover(flight: Flight, placement: Placement, state: TakeoverState):
    placement.takeover_state = state

    if placement.takeover_reason is None:
        placement.takeover_reason = state

        match state:
            case TakeoverState.FEED:
                action = LastActionType.TOOKOVER_FEED
            case TakeoverState.PICK:
                action = LastActionType.TOOKOVER_PICK
            case TakeoverState.ALIGN:
                action = LastActionType.TOOKOVER_ALIGN

        _set_last_action(
            flight,
            placement,
            action,
        )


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


def _abandon_takeover(flight: Flight, placement: Placement, state: TakeoverState):
    placement.clear_takeover()

    match state:
        case TakeoverState.FEED:
            action = LastActionType.ABANDONED_FEED
        case TakeoverState.PICK:
            action = LastActionType.ABANDONED_PICK
        case TakeoverState.ALIGN:
            action = LastActionType.ABANDONED_ALIGN

    _set_last_action(
        flight,
        placement,
        action,
    )


#
# Feeding
#


def start_feeding(
    flight: Flight,
) -> Result[Feeder, NoFeederError]:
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

    placement.feed_timespan = Timespan()

    feeder = flight.job.feeder_for_part(placement.part.name)

    _set_last_action(
        flight,
        placement,
        LastActionType.STARTED_FEEDING,
    )

    if feeder is None:
        return Err(NoFeederError(placement.part.name))

    placement.feeder_name = feeder.name

    return Ok(feeder)


def finish_feeding(flight: Flight, result: feeders.FeedResult) -> bool:
    placement = flight.expect_current_placement

    placement.state.assert_in(PlacementState.FEEDING)
    placement.feed_count += 1
    placement.feed_timespan = _finish_timespan(placement.feed_timespan)

    match result:
        case Ok(fed_part):
            placement.machine_feed_result = Ok(fed_part)
            placement.state = PlacementState.FED

            success = True

        case Err(error):
            placement.machine_feed_result = Err(
                FeedError(
                    message="feeder error",
                    reason=FeedFailedReason.FEEDER,
                    error=error,
                )
            )
            placement.state = PlacementState.FEED_FAILED

            success = False

        case _:
            msg = f"unexpected feed result type, got {type(result)!r}: {result!r}"
            raise TypeError(msg)

    _set_last_action(
        flight,
        placement,
        LastActionType.FED if success else LastActionType.FEED_FAILED,
    )

    return success


def start_retry_feed(flight: Flight) -> bool:
    placement = flight.expect_current_placement

    if placement.takeover_state:
        _enter_takeover(flight, placement, TakeoverState.FEED)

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

    _enter_takeover(flight, placement, TakeoverState.FEED)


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
            (placement.feed_info is not None, "feed info must set to confirm feed"),
            (is_ok(placement.feed_result), "must have successful feed to confirm"),
        ),
    )

    placement.operator_feed_result = placement.feed_result

    _set_last_action(
        flight,
        placement,
        LastActionType.CONFIRMED_FED,
    )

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

    _abandon_takeover(
        flight,
        placement,
        TakeoverState.FEED,
    )


#
# Picking
#


def start_picking(flight: Flight) -> FeedInfo:
    placement = flight.expect_current_placement
    feed_info = placement.feed_info

    placement.state = placement.state.transition(
        (
            PlacementState.FED,
            PlacementState.PICKED,
            PlacementState.PICK_FAILED,
            PlacementState.DISCARDED,
        ),
        PlacementState.PICKING,
        (feed_info is not None, "feed info must be set to start picking"),
    )
    assert feed_info is not None

    placement.clear_align()
    # NOTE: Keep adjusted pick position here, so the operator can adjust the position before retrying automatic pick.
    placement.clear_pick(clear_pick_position=False)

    placement.pick_timespan = Timespan()

    _set_last_action(
        flight,
        placement,
        LastActionType.STARTED_PICKING,
    )

    if (adjusted := placement.adjusted_pick_position) is not None:
        feed_info = feed_info.with_pick_position(adjusted)

    return feed_info


def finish_picking(flight: Flight, result: PickResult) -> bool:
    placement = flight.expect_current_placement

    placement.state.assert_in(PlacementState.PICKING)

    placement.machine_pick_result = result
    placement.pick_count += 1
    placement.pick_timespan = _finish_timespan(placement.pick_timespan)

    match result:
        case Ok():
            placement.state = PlacementState.PICKED
            success = True

        case Err():
            placement.state = PlacementState.PICK_FAILED
            success = False

    _set_last_action(
        flight,
        placement,
        LastActionType.PICKED if success else LastActionType.PICK_FAILED,
    )

    return success


def start_retry_pick(flight: Flight) -> bool:
    placement = flight.expect_current_placement

    if placement.takeover_state:
        _enter_takeover(flight, placement, TakeoverState.PICK)

    return placement.is_discardable


def takeover_pick(flight: Flight):
    placement = flight.expect_current_placement

    placement.state.assert_in(
        PlacementState.PICKING,
        PlacementState.PICKED,
        PlacementState.PICK_FAILED,
    )

    placement.operator_pick_result = None

    _enter_takeover(flight, placement, TakeoverState.PICK)


def adjust_pick_position(flight: Flight, position: Vec3):
    placement = flight.expect_current_placement

    placement.expect_takeover_pick()
    placement.state.assert_in(PlacementState.PICKED, PlacementState.PICK_FAILED)

    placement.adjusted_pick_position = position

    _set_last_action(
        flight,
        placement,
        LastActionType.ADJUSTED_PICK_POSITION,
    )


def confirm_picked(flight: Flight) -> ConfirmPickedResult:
    placement = flight.expect_current_placement

    placement.expect_takeover_pick()

    feed_info = placement.feed_info
    assert feed_info is not None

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

    _set_last_action(
        flight,
        placement,
        LastActionType.CONFIRMED_PICKED,
    )

    return ConfirmPickedResult(
        continue_to_align=continue_to_align,
        feeder_name=feed_info.feeder_name,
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

    _abandon_takeover(
        flight,
        placement,
        TakeoverState.PICK,
    )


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
    assert placement.feed_info is not None

    placement.clear_align()
    placement.align_timespan = Timespan()
    placement.target_part_pose = TargetPartPose.create(
        placement.part,
        placement.feed_info,
        placement.destination_pose,
    )

    _set_last_action(
        flight,
        placement,
        LastActionType.STARTED_ALIGNING,
    )

    return placement.target_part_pose, placement.detection_options


def finish_machine_aligning(flight: Flight, result: MachineAlignResult) -> bool:
    placement = flight.expect_current_placement

    placement.state.assert_in(PlacementState.ALIGNING)

    placement.machine_align_result = result
    placement.machine_align_count += 1
    placement.adjusted_part_pose = None
    placement.align_timespan = _finish_timespan(placement.align_timespan)

    match result:
        case Ok(value):
            placement.last_part_pose = value.pose
            placement.state = PlacementState.ALIGNED
            success = True

        case Err(err):
            placement.last_part_pose = err.pose
            placement.state = PlacementState.ALIGN_FAILED
            success = True

    _set_last_action(
        flight,
        placement,
        LastActionType.ALIGNED if success else LastActionType.ALIGN_FAILED,
    )

    return success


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

    _enter_takeover(flight, placement, TakeoverState.ALIGN)


def adjust_detection_options(flight: Flight, options: DetectionOptions):
    placement = flight.expect_current_placement
    placement.expect_takeover_align()
    placement.adjusted_detection_options = options

    _set_last_action(
        flight,
        placement,
        LastActionType.ADJUSTED_ALIGN_OPTIONS,
    )


def adjust_part_pose(flight: Flight, pose: PartPose):
    placement = flight.expect_current_placement
    placement.expect_takeover_align()
    placement.adjusted_part_pose = pose

    _set_last_action(
        flight,
        placement,
        LastActionType.ADJUSTED_PART_POSE,
    )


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
        LastActionType.CONFIRMED_ALIGNED,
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

    _abandon_takeover(
        flight,
        placement,
        TakeoverState.ALIGN,
    )


#
# Placing
#


def start_placing(flight: Flight) -> tuple[PartPose, PlacementPose]:
    placement = flight.expect_current_placement

    placement.state = placement.state.transition(
        (PlacementState.ALIGNED,),
        PlacementState.PLACING,
    )
    placement.align_timespan = Timespan()

    assert placement.part_pose is not None

    _set_last_action(
        flight,
        placement,
        LastActionType.STARTED_PLACING,
    )

    return placement.part_pose, placement.job.pose


def finish_placing(flight: Flight):
    placement = flight.expect_current_placement

    placement.state = placement.state.transition(
        PlacementState.PLACING,
        PlacementState.PLACED,
    )
    placement.align_timespan = _finish_timespan(placement.align_timespan)

    _set_last_action(
        flight,
        placement,
        LastActionType.PLACED,
    )


#
# Discarding
#


def start_discarding(flight: Flight):
    placement = flight.expect_current_placement

    placement.state = placement.state.transition(
        DISCARDABLE_STATES,
        PlacementState.DISCARDING,
    )

    _set_last_action(
        flight,
        placement,
        LastActionType.STARTED_DISCARDING,
    )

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
        LastActionType.DISCARDED,
    )
