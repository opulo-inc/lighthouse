# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Final, Self

from glimmer.common.geometry import Angle, Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.result import Err, Ok, Result, is_ok
from glimmer.common.statemachine import InvalidStateError, StateEnum
from glimmer.dogfood.app import feeders, job
from glimmer.dogfood.app.managed_images import ImageOrRef, ImageRef
from glimmer.pnp.placement_pose import PlacementPose

from .last_action import LastAction, LastActionType

if TYPE_CHECKING:
    from .board import Board
    from .flight import Flight


class PlacementState(StateEnum):
    # Initial
    NOT_STARTED = enum.auto()
    STARTED = enum.auto()
    # Feeding
    FEEDING = enum.auto()
    FEED_FAILED = enum.auto()
    FED = enum.auto()
    # Picking
    PICKING = enum.auto()
    PICK_FAILED = enum.auto()
    PICKED = enum.auto()
    # Aligning
    ALIGNING = enum.auto()
    ALIGN_FAILED = enum.auto()
    ALIGNED = enum.auto()
    # Placing
    PLACING = enum.auto()
    PLACED = enum.auto()
    # Discarded
    DISCARDING = enum.auto()
    DISCARDED = enum.auto()
    # Final
    DONE = enum.auto()


DISCARDABLE_STATES = {
    PlacementState.PICKED,
    PlacementState.PICK_FAILED,
    PlacementState.ALIGN_FAILED,
    PlacementState.ALIGNED,
}


class TakeoverState(StateEnum):
    FEED = enum.auto()
    PICK = enum.auto()
    ALIGN = enum.auto()


class FailedReason(StateEnum):
    FEED = enum.auto()
    PICK = enum.auto()
    ALIGN = enum.auto()
    OPERATOR = enum.auto()


class PlacementOutcome(StateEnum):
    PLACED = enum.auto()

    SKIPPED = enum.auto()
    """The operator chose to skip this placement before it was started."""

    CANCELLED = enum.auto()
    """The operator chose to cancel this placement after it was started."""

    FAILED = enum.auto()
    """The placement failed during automatic operation."""


@dataclass(kw_only=True, slots=True, repr=False)
class Placement:
    flight: Final[Flight]
    board: Final[Board]
    job: Final[job.Placement]

    state: PlacementState = field(init=False, default=PlacementState.NOT_STARTED)
    outcome: PlacementOutcome | None = field(init=False, default=None)
    failed_reason: FailedReason | None = field(init=False, default=None)

    # NOTE: This object keeps a lot of state related to specific phases, so most non-init properties are organized
    # alongside the relevant phase methods for clarity. This class can be conceptualized as somewhat hierarchical state
    # machine, with five major phases (feeding, picking, aligning, placing, and discarding), each with their own
    # sub-state and relevant data, as well as a takeover metastate, and finalizers.

    def __post_init__(self):
        self.board.placements[self.name] = self
        # NOTE: Cache placement pose here to avoid the overhead in recalculating it every time it's accessed, it should
        # not change during the flight.
        self.destination_pose = self.job.pose

        self.target_part_pose = TargetPartPose.create(self.part, self.destination_pose)

    @property
    def name(self) -> str:
        return self.job.name

    @property
    def board_name(self) -> str:
        return self.board.job.name

    @property
    def part(self) -> job.Part:
        part = self.job.resolved_part
        assert part is not None, "placement part unexpectedly None"
        return part

    @property
    def is_in_progress(self) -> bool:
        return self.state not in (
            PlacementState.NOT_STARTED,
            PlacementState.DONE,
        )

    @property
    def is_done(self) -> bool:
        return self.state == PlacementState.DONE

    @property
    def was_placed(self) -> bool:
        return self.outcome == PlacementOutcome.PLACED

    def start(self):
        self.state = self.state.transition(
            PlacementState.NOT_STARTED,
            PlacementState.STARTED,
        )
        self.outcome = None
        self._set_last_action(LastActionType.STARTED_PLACEMENT)

    def _set_last_action(self, action_type: LastActionType):
        # TODO: I don't like that Placement (and Board) directly modifies Flight's state. Some alternatives to consider:
        # - Use an event and have flight listen, but that adds complexity and indirection. My least favorite.
        # - Return the last action from mutating methods, or set a 'last_action' property on this class and then have
        #   the service handle updating it on flight, but that does push some domain logic up to the service layer.
        #   This has some precedence in the `Confirm*Result` types and their instructions for updating the Job, so
        #   it wouldn't be out of place but it would be much more pervasive.
        # - Lift all mutations up into a "domain service"/operations module, but that is a much larger refactor.
        #   However, this feels like the most "clean" option.
        self.flight.last_action = LastAction(
            type=action_type,
            board=self.board_name,
            placement=self.name,
        )

    #
    # Takeover
    #

    takeover_state: TakeoverState | None = field(init=False, default=None)
    takeover_reason: TakeoverState | None = field(init=False, default=None)
    # NOTE: We keep takeover_reason and takeover_state separate to allow us to move through multiple takeover states
    # during a single takeover (e.g. feed -> pick -> align) while still being able to know the original reason for
    # the takeover.

    def _clear_takeover(self):
        self.takeover_reason = None
        self.takeover_state = None

    def _expect_takeover(self, state: TakeoverState):
        if self.takeover_state != state:
            msg = f"not in {state.value} takeover"
            raise InvalidStateError(msg)

    def _enter_takeover(self, state: TakeoverState):
        self.takeover_state = state
        if self.takeover_reason is None:
            self.takeover_reason = state

    def _advance_takeover(self) -> TakeoverState | None:
        match self.takeover_state, self.takeover_reason:
            case TakeoverState.FEED, TakeoverState.FEED:
                self._clear_takeover()
            case TakeoverState.FEED, _:
                self.takeover_state = TakeoverState.PICK
            case TakeoverState.PICK, TakeoverState.PICK:
                self._clear_takeover()
            case TakeoverState.PICK, _:
                self.takeover_state = TakeoverState.ALIGN
            case TakeoverState.ALIGN, TakeoverState.ALIGN:
                self._clear_takeover()
            case _, _:
                self._clear_takeover()
        return self.takeover_state

    #
    # Feeding
    #

    feed_count: int = field(init=False, default=0)
    feeder_name: str | None = field(init=False, default=None)
    """The name of the feeder that will be used to feed the part."""
    # NOTE: This is set when `start_feeding` is called. This is separate from `feed_result`, which is only set after
    # `finish_feeding` is called.

    machine_feed_result: FeedResult | None = field(init=False, default=None)
    operator_feed_result: FeedResult | None = field(init=False, default=None)

    @property
    def feed_result(self) -> FeedResult | None:
        """The effective feed result, which is either the operator's takeover result or the machine's feed result."""
        if self.operator_feed_result is not None:
            return self.operator_feed_result
        return self.machine_feed_result

    @property
    def fed_part(self) -> feeders.FedPart | None:
        if is_ok(self.feed_result):
            return self.feed_result.value
        return None

    def _clear_feed(self):
        self.machine_feed_result = None
        self.operator_feed_result = None
        self.feeder_name = None

    def start_feeding(self, feeder_name: str):
        self.state = self.state.transition(
            (
                PlacementState.STARTED,
                PlacementState.FEED_FAILED,
                PlacementState.FED,
                PlacementState.PICK_FAILED,
                PlacementState.DISCARDED,
            ),
            PlacementState.FEEDING,
        )

        self._clear_align()
        # NOTE: Clear the adjusted pick position as well, since a new feeder with a different position may be used.
        self._clear_pick(clear_pick_position=True)
        self._clear_feed()

        self.feeder_name = feeder_name

    # TODO: Should this take our own FeedResult instead of feeders.FeedResult?
    def finish_feeding(self, result: feeders.FeedResult) -> bool:
        self.state.assert_in(PlacementState.FEEDING)
        self.feed_count += 1

        self._set_last_action(LastActionType.FED_PLACEMENT)

        match result:
            case Ok(fed_part):
                self.machine_feed_result = Ok(fed_part)
                self.state = PlacementState.FED
                return True

            case Err(error):
                self.machine_feed_result = Err(
                    FeedError(
                        message="feeder error",
                        reason=FeedFailedReason.FEEDER,
                        error=error,
                    )
                )
                self.state = PlacementState.FEED_FAILED
                return False

    def start_retry_feed(self) -> bool:
        if self.takeover_state:
            self._enter_takeover(TakeoverState.FEED)

        return self.is_discardable

    def takeover_feed(self):
        self.state.assert_in(
            PlacementState.FEEDING,
            PlacementState.FED,
            PlacementState.FEED_FAILED,
            PlacementState.DISCARDING,
            PlacementState.DISCARDED,
        )

        self.operator_feed_result = None

        self._enter_takeover(TakeoverState.FEED)

    def expect_takeover_feed(self):
        self._expect_takeover(TakeoverState.FEED)

    def confirm_fed(self) -> bool:
        # TODO: Unlike other confirm methods, feed requires a successful fed part to be set to confirm, since there
        # is otherwise no way for us to know the pick position. If we have the service resolve both feeder name *and*
        # expected pick position before calling start_feeding, we can allow confirm without a successful fed part here.
        self.expect_takeover_feed()
        self.state = self.state.transition(
            ...,
            PlacementState.FED,
            (
                (self.fed_part is not None, "fed part must set to confirm feed"),
                (is_ok(self.feed_result), "must have successful feed to confirm"),
            ),
        )

        self.operator_feed_result = self.feed_result

        return self._advance_takeover() == TakeoverState.PICK

    def abandon_feed(self):
        self.expect_takeover_feed()

        self.state = self.state.transition(
            ...,
            PlacementState.FEED_FAILED,
        )

        self.operator_feed_result = Err(
            FeedError(
                message="abandoned by operator",
                reason=FeedFailedReason.OPERATOR,
            )
        )

        self._clear_takeover()

    #
    # Picking
    #

    pick_count: int = field(init=False, default=0)
    machine_pick_result: PickResult | None = field(init=False, default=None)
    operator_pick_result: PickResult | None = field(init=False, default=None)
    adjusted_pick_position: Vec3 | None = field(init=False, default=None)

    @property
    def pick_position(self) -> Vec3 | None:
        if (pos := self.adjusted_pick_position) is not None:
            return pos
        if (part := self.fed_part) is not None:
            return part.pick_position
        return None

    @property
    def pick_result(self) -> PickResult | None:
        if self.operator_pick_result is not None:
            return self.operator_pick_result
        return self.machine_pick_result

    @property
    def picked_part(self) -> PickedPart | None:
        if is_ok(self.pick_result):
            return self.pick_result.value
        return None

    def _clear_pick(self, *, clear_pick_position: bool):
        self.machine_pick_result = None
        self.operator_pick_result = None

        if clear_pick_position:
            self.adjusted_pick_position = None

    def start_picking(self) -> StartPickingResult:
        self.state = self.state.transition(
            (
                PlacementState.FED,
                PlacementState.PICKED,
                PlacementState.PICK_FAILED,
                PlacementState.DISCARDED,
            ),
            PlacementState.PICKING,
        )

        self._clear_align()
        # NOTE: Keep adjusted pick position here, so the operator can adjust the position before retrying automatic
        # pick.
        self._clear_pick(clear_pick_position=False)

        assert self.fed_part is not None
        assert self.pick_position is not None

        return StartPickingResult(
            part=self.part,
            fed_part=self.fed_part,
            pick_position=self.pick_position,
        )

    def finish_picking(self, result: PickResult) -> bool:
        self.state.assert_in(PlacementState.PICKING)
        self.machine_pick_result = result
        self.pick_count += 1

        self._set_last_action(LastActionType.PICKED_PLACEMENT)

        match result:
            case Ok():
                self.state = PlacementState.PICKED
                return True

            case Err():
                self.state = PlacementState.PICK_FAILED
                return False

    def start_retry_pick(self) -> bool:
        if self.takeover_state:
            self._enter_takeover(TakeoverState.PICK)
        return self.is_discardable

    def expect_takeover_pick(self):
        self._expect_takeover(TakeoverState.PICK)

    def takeover_pick(self):
        self.state.assert_in(
            PlacementState.PICKING,
            PlacementState.PICKED,
            PlacementState.PICK_FAILED,
        )

        self.operator_pick_result = None

        self._enter_takeover(TakeoverState.PICK)

    def adjust_pick_position(self, position: Vec3):
        self.expect_takeover_pick()
        self.state.assert_in(PlacementState.PICKED, PlacementState.PICK_FAILED)
        self.adjusted_pick_position = position

    def confirm_picked(self) -> ConfirmPickedResult:
        self.expect_takeover_pick()
        assert self.feeder_name is not None

        self.state = self.state.transition(
            ...,
            PlacementState.PICKED,
        )

        self.operator_pick_result = Ok(
            PickedPart(
                by=PickedBy.OPERATOR,
                position=self.pick_position,
            )
        )

        return ConfirmPickedResult(
            continue_to_align=self._advance_takeover() == TakeoverState.ALIGN,
            feeder_name=self.feeder_name,
            modified_pick_position=self.adjusted_pick_position,
        )

    def abandon_pick(self):
        self.state = self.state.transition(
            ...,
            PlacementState.PICK_FAILED,
        )

        self.operator_pick_result = Err(
            PickError(
                message="abandoned by operator",
                reason=PickFailedReason.OPERATOR,
            )
        )

        self._clear_takeover()

    #
    # Aligning
    #

    destination_pose: PlacementPose = field(init=False)
    target_part_pose: TargetPartPose = field(init=False)

    machine_align_count: int = field(init=False, default=0)
    machine_align_result: MachineAlignResult | None = field(init=False, default=None)

    last_part_pose: PartPose | None = field(init=False, default=None)
    """The part pose from the last align attempt, used to determine if the operator has made adjustments during takeover."""

    adjusted_part_pose: PartPose | None = field(init=False, default=None)
    adjusted_detection_options: DetectionOptions | None = field(init=False, default=None)

    operator_align_result: AlignResult | None = field(init=False, default=None)

    def _clear_align(self):
        self.machine_align_result = None
        self.operator_align_result = None
        self.adjusted_part_pose = None
        self.last_part_pose = None
        # NOTE: Keep adjusted detection options and count

    @property
    def part_pose(self) -> PartPose | None:
        """The _effective_ part pose, which is, in order of priority:
        - The operator-adjusted pose, if in takeover and the operator has adjusted the pose.
        - The pose after the last align attempt, if in takeover and operator has not adjusted the pose.
        - The pose from the effective aligned part, if any.
        """
        if self.takeover_state == TakeoverState.ALIGN:
            if (pose := self.adjusted_part_pose) is not None:
                return pose
            if (pose := self.last_part_pose) is not None:
                return pose
        if (aligned := self.aligned_part) is not None:
            return aligned.pose
        return None

    @property
    def align_result(self) -> AlignResult | None:
        """The _effective_ align result, which is either the one confirmed during operator takeover or the vision result."""
        if self.operator_align_result is not None:
            return self.operator_align_result
        return self.machine_align_result

    @property
    def aligned_part(self) -> AlignedPart | None:
        """The _effective_ aligned part from the effective align result, if any."""
        if is_ok(self.align_result):
            return self.align_result.value
        return None

    @property
    def machine_aligned_part(self) -> MachineAlignedPart | None:
        if is_ok(self.machine_align_result):
            return self.machine_align_result.value
        return None

    @property
    def detection_options(self) -> DetectionOptions:
        """The effective detection options to use for alignment, either adjusted by the operator or from the job part."""
        if (options := self.adjusted_detection_options) is not None:
            return options
        return DetectionOptions(
            size=self.part.size,
            light_sensitivity=self.part.light_sensitivity,
        )

    def start_machine_aligning(self) -> tuple[TargetPartPose, DetectionOptions]:
        self.state = self.state.transition(
            (
                PlacementState.PICKED,
                PlacementState.ALIGN_FAILED,
                PlacementState.ALIGNED,
            ),
            PlacementState.ALIGNING,
        )

        self._clear_align()

        return self.target_part_pose, self.detection_options

    def finish_machine_aligning(self, result: MachineAlignResult) -> bool:
        self.state.assert_in(PlacementState.ALIGNING)
        self.machine_align_result = result
        self.machine_align_count += 1
        self.adjusted_part_pose = None

        self._set_last_action(LastActionType.ALIGNED_PLACEMENT)

        match result:
            case Ok(value):
                self.last_part_pose = value.pose
                self.state = PlacementState.ALIGNED
                return True

            case Err(err):
                self.last_part_pose = err.pose
                self.state = PlacementState.ALIGN_FAILED
                return False

    def expect_takeover_align(self):
        self._expect_takeover(TakeoverState.ALIGN)

    def takeover_align(self, initial_pose: PartPose):
        self.state.assert_in(
            PlacementState.ALIGNING,
            PlacementState.ALIGNED,
            PlacementState.ALIGN_FAILED,
        )

        self.last_part_pose = initial_pose

        if self.machine_aligned_part is None or initial_pose != self.machine_aligned_part.pose:
            self.adjusted_part_pose = initial_pose

        self._enter_takeover(TakeoverState.ALIGN)

    def adjust_detection_options(self, options: DetectionOptions):
        self.expect_takeover_align()
        self.adjusted_detection_options = options

    def adjust_part_pose(self, pose: PartPose):
        self.expect_takeover_align()
        self.adjusted_part_pose = pose

    def confirm_aligned(self) -> ConfirmAlignedResult:
        self.expect_takeover_align()

        # If the operator hasn't modified the pose and there is a valid machine align result, use that.
        if self.adjusted_part_pose is None and (aligned_part := self.machine_aligned_part) is not None:
            confirmed = aligned_part
        # Otherwise, derive an operator-aligned part using either the operator-adjusted pose or the pose at takeover.
        elif (pose := self.part_pose) is not None:
            confirmed = OperatorAlignedPart(pose=pose)
        else:
            confirmed = None

        self.state = self.state.transition(
            ...,
            PlacementState.ALIGNED,
            (confirmed is not None, "unexpectedly have no pose to confirm aligned"),
        )
        assert confirmed is not None

        self.operator_align_result = Ok(confirmed)

        # Clear this, since the adjusted aligned part is now reflected in the operator align result.
        self.adjusted_part_pose = None

        self._set_last_action(LastActionType.ALIGNED_PLACEMENT)

        self._advance_takeover()

        if confirmed.by == AlignedBy.MACHINE:
            modified_options = self.adjusted_detection_options
        else:
            modified_options = None

        result = ConfirmAlignedResult(
            part=self.part,
            modified_detection_options=modified_options,
        )

        return result

    def abandon_align(self):
        self.state = self.state.transition(
            ...,
            PlacementState.ALIGN_FAILED,
        )

        self.operator_align_result = Err(OperatorAlignError())

        self._clear_takeover()

    #
    # Placing
    #

    def start_placing(self) -> tuple[PartPose, PlacementPose]:
        self.state = self.state.transition(
            (PlacementState.ALIGNED,),
            PlacementState.PLACING,
        )
        assert self.part_pose is not None
        return self.part_pose, self.job.pose

    def finish_placing(self):
        self.state.assert_in(PlacementState.PLACING)
        self.state = PlacementState.PLACED
        self._set_last_action(LastActionType.PLACED_PLACEMENT)

    #
    # Discarding
    #

    discard_count: int = field(init=False, default=0)

    @property
    def is_discardable(self) -> bool:
        return self.state in DISCARDABLE_STATES

    def start_discarding(self):
        self.state = self.state.transition(
            DISCARDABLE_STATES,
            PlacementState.DISCARDING,
        )
        return self.part

    def finish_discarding(self):
        self.state = self.state.transition(
            PlacementState.DISCARDING,
            PlacementState.DISCARDED,
        )
        self.discard_count += 1
        self._set_last_action(LastActionType.DISCARDED_PLACEMENT)

    #
    # Finalizers: cancel, skip, fail, and finish
    #

    @property
    def is_cancellable(self) -> bool:
        return self.state not in (PlacementState.NOT_STARTED, PlacementState.DONE)

    def cancel(self):
        """An operator-initiated action for cancelling a placement that is *in-progress*.

        Use `skip()` for cancelling placements that have not yet started."""
        if not self.is_cancellable:
            msg = f"can not cancel a placement {self.name}, it is not in progress, but is in state {self.state.value}"
            raise InvalidStateError(msg)

        self.state = PlacementState.DONE
        self.outcome = PlacementOutcome.CANCELLED
        self._set_last_action(LastActionType.CANCELLED_PLACEMENT)

    @property
    def is_skippable(self) -> bool:
        return self.state == PlacementState.NOT_STARTED

    def skip(self):
        """Skip is an operator-initiated action for cancelling a placement that has *not yet started*."""
        if not self.is_skippable:
            msg = "can not skip a placement that has already started"
            raise InvalidStateError(msg)

        self.state = PlacementState.DONE
        self.outcome = PlacementOutcome.SKIPPED
        self._set_last_action(LastActionType.SKIPPED_PLACEMENT)

    def fail(self, reason: FailedReason):
        """Fail is a called by `advance()` to mark the placement as failed during automatic operation."""
        self.state = self.state.transition(
            ...,
            PlacementState.DONE,
            (not self.is_done, "can not mark already done placement as failed"),
        )
        self.outcome = PlacementOutcome.FAILED
        self.failed_reason = reason
        self._set_last_action(LastActionType.FAILED_PLACEMENT)

    def finish(self):
        self.state = self.state.transition(
            PlacementState.PLACED,
            PlacementState.DONE,
        )
        self.outcome = PlacementOutcome.PLACED
        self._set_last_action(LastActionType.FINISHED_PLACEMENT)

    reset_count: int = field(init=False, default=0)

    def reset(self):
        """Reset the placement to its initial state, allowing it to be started again."""
        self.state = self.state.transition(PlacementState.DONE, PlacementState.NOT_STARTED)
        self.reset_count += 1
        self.outcome = None
        self.failed_reason = None
        self._clear_takeover()
        self._clear_feed()
        self._clear_pick(clear_pick_position=True)
        self._clear_align()
        self._set_last_action(LastActionType.RESET_PLACEMENT)


class FeedFailedReason(StateEnum):
    UNKNOWN = enum.auto()
    OPERATOR = enum.auto()
    FEEDER = enum.auto()


@dataclass(frozen=True, slots=True, kw_only=True)
class FeedError:
    message: str
    reason: FeedFailedReason = FeedFailedReason.UNKNOWN
    error: Exception | None = None


type FeedResult = Result[feeders.FedPart, FeedError]


@dataclass(kw_only=True, frozen=True, slots=True)
class StartPickingResult:
    part: job.Part
    fed_part: feeders.FedPart
    pick_position: Vec3


class PickedBy(StateEnum):
    MACHINE = enum.auto()
    OPERATOR = enum.auto()


@dataclass(kw_only=True, frozen=True, slots=True)
class PickedPart:
    by: PickedBy
    position: Vec3 | None
    """The position where the part was picked. This can be None if the operator manually confirmed after a failed machine pick."""


class PickFailedReason(StateEnum):
    UNKNOWN = enum.auto()
    OPERATOR = enum.auto()
    MACHINE = enum.auto()
    VACUUM = enum.auto()


@dataclass(frozen=True, slots=True, kw_only=True)
class PickError:
    message: str
    reason: PickFailedReason = PickFailedReason.UNKNOWN
    error: Exception | None = None


type PickResult = Result[PickedPart, PickError]


@dataclass(kw_only=True, frozen=True, slots=True)
class ConfirmPickedResult:
    continue_to_align: bool
    feeder_name: str
    modified_pick_position: Vec3 | None

    @property
    def has_job_modifications(self) -> bool:
        return self.modified_pick_position is not None

    def apply_job_modifications(self, job: job.Job):
        if (position := self.modified_pick_position) is None:
            return

        feeder = job.feeders[self.feeder_name]
        feeder.pick_position = position


@dataclass(kw_only=True, frozen=True, slots=True)
class DetectionOptions:
    size: Vec2 | float
    light_sensitivity: float

    @property
    def diameter(self):
        match self.size:
            case Vec2() as v:
                return max(v)
            case int() | float() as d:
                return d


@dataclass(frozen=True, slots=True, kw_only=True)
class TargetPartPose:
    nozzle: str
    """The nozzle to use, from `Part.nozzle`"""

    part_name: str
    """The name of the part being placed, from `Part.name`"""

    part_thickness: float
    """The part thickness, from `Part.thickness`, used to determine the correct placement height."""

    destination_rotation: Angle
    """The final world rotation of the placement, from `PlacementPose.world_rotation`"""

    initial_rotation: Angle
    """The initial rotation of the part when picked, copied from `Part.rotation_in_tape`."""
    # TODO: feeders can introduce additional rotation due to their placement on the machine, for
    # example, feeders on the back rail will have an additional 180 degrees of rotation. Eventually
    # this should be accounted for.

    @property
    def estimated_nozzle_rotation(self) -> Angle:
        """The estimated nozzle rotation needed to achieve the target world rotation, based on the initial rotation of
        the part when picked and the intended world rotation."""
        return -self.initial_rotation + self.destination_rotation

    @classmethod
    def create(cls, part: job.Part, destination: PlacementPose):
        return cls(
            nozzle=part.nozzle,
            part_name=part.name,
            part_thickness=part.thickness,
            destination_rotation=destination.world_rotation,
            initial_rotation=part.rotation_in_tape,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class PartPose:
    target: TargetPartPose

    reference_position: Vec3
    """The part alignment reference (bottom camera) position."""

    head_position: Vec2
    """The actual, absolute position of the machine's *head* when alignment was captured."""

    nozzle_position: Vec3
    """The actual, absolute position of the nozzle when alignment was captured."""

    nozzle_rotation: Angle
    """The actual, absolute rotation of the nozzle."""

    @property
    def nozzle(self) -> str:
        return self.target.nozzle

    @property
    def offset_from_reference(self) -> Vec3:
        """The offset from the part's reference position to the nozzle, such that reference + offset_from_reference == nozzle_position.

        This is the conventional offset when viewed from the bottom camera, such that positive values move the part
        towards the top-right of the image and negative values move it towards the bottom-left.
        """
        return self.nozzle_position - self.reference_position

    @property
    def offset_from_head(self) -> Vec2:
        """The offset from the machine's head to the part's center, such that head_position + offset_from_head == reference.

        This is used to place the part, removing the nozzle kinematics from the movement calculation.
        """
        return self.reference_position.xy - self.head_position

    def with_position_and_rotation(
        self, *, head_position: Vec2, nozzle_position: Vec3, nozzle_rotation: Angle
    ) -> PartPose:
        return replace(
            self,
            head_position=head_position,
            nozzle_position=nozzle_position,
            nozzle_rotation=nozzle_rotation,
        )


class AlignedBy(StateEnum):
    MACHINE = enum.auto()
    OPERATOR = enum.auto()


@dataclass(kw_only=True, frozen=True, slots=True)
class MachineAlignedPart:
    by: Final[AlignedBy] = field(init=False, default=AlignedBy.MACHINE)
    pose: PartPose
    detection_options: DetectionOptions
    image: ImageOrRef | None = None

    def with_image_ref(self, image_ref: ImageRef | None):
        return replace(
            self,
            image=image_ref,
        )


@dataclass(kw_only=True, frozen=True, slots=True)
class OperatorAlignedPart:
    by: Final[AlignedBy] = field(init=False, default=AlignedBy.OPERATOR)
    pose: PartPose


@dataclass(frozen=True, slots=True, kw_only=True)
class MachineAlignError:
    by: Final[AlignedBy] = field(init=False, default=AlignedBy.MACHINE)
    pose: PartPose
    """The pose that the machine ended up with after the attempt"""

    message: str
    image: ImageOrRef | None = None
    error: Exception | None = None

    def with_image_ref(self, image_ref: ImageRef) -> Self:
        return replace(
            self,
            image=image_ref,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class OperatorAlignError:
    by: Final[AlignedBy] = field(init=False, default=AlignedBy.OPERATOR)
    message: Final[str] = field(init=False, default="abandoned by operator")


type AlignedPart = MachineAlignedPart | OperatorAlignedPart
type AlignError = MachineAlignError | OperatorAlignError
type MachineAlignResult = Result[MachineAlignedPart, MachineAlignError]
# NOTE: This union is intentional: the operator can confirm a machine-aligned part without modifications.
type OperatorAlignResult = Result[OperatorAlignedPart | MachineAlignedPart, OperatorAlignError]
type AlignResult = MachineAlignResult | OperatorAlignResult


@dataclass(frozen=True, slots=True, kw_only=True)
class ConfirmAlignedResult:
    part: job.Part
    modified_detection_options: DetectionOptions | None

    @property
    def has_job_modifications(self) -> bool:
        return self.modified_detection_options is not None

    def apply_job_modifications(self, job: job.Job):
        if (options := self.modified_detection_options) is None:
            return

        part = job.parts[self.part.name]
        part.size = Vec2(options.diameter, options.diameter)
        part.light_sensitivity = options.light_sensitivity
