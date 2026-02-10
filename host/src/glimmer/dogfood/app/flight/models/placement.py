# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field, replace
from types import EllipsisType
from typing import TYPE_CHECKING, Final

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

    pose: PlacementPose = field(init=False)

    # NOTE: This object keeps a lot of state related to specific phases, so most non-init properties are organized
    # alongside the relevant phase methods for clarity.

    def __post_init__(self):
        self.board.placements[self.name] = self
        # NOTE: Cache placement pose here to avoid the overhead in recalculating it every time it's accessed, it should
        # not change during the flight.
        self.pose = self.job.pose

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

    @property
    def is_takeover(self) -> bool:
        return self.takeover_state is not None

    def _expect_takeover(self, state: TakeoverState | EllipsisType = ...):
        if state is ...:
            if self.takeover_state is None:
                msg = "not in takeover"
                raise InvalidStateError(msg)
            return

        if self.takeover_state != state:
            msg = f"not in {state.value} takeover"
            raise InvalidStateError(msg)

    def _enter_takeover(self, state: TakeoverState):
        self.takeover_state = state
        if self.takeover_reason is None:
            self.takeover_reason = state

    def _advance_takeover(self) -> TakeoverState | None:
        self._expect_takeover()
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

    def _clear_takeover(self):
        self.takeover_reason = None
        self.takeover_state = None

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

    def start_picking(self) -> tuple[job.Part, feeders.FedPart, Vec3]:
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

        return self.part, self.fed_part, self.pick_position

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

    def confirm_picked(self) -> bool:
        self.expect_takeover_pick()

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

        return self._advance_takeover() == TakeoverState.ALIGN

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

    align_count: int = field(init=False, default=0)
    machine_align_result: AlignResult | None = field(init=False, default=None)
    operator_align_result: AlignResult | None = field(init=False, default=None)
    aligned_part_at_takeover: AlignedPart | None = field(init=False, default=None)
    adjusted_detection_options: DetectionOptions | None = field(init=False, default=None)
    adjusted_aligned_part: AlignedPart | None = field(init=False, default=None)

    @property
    def align_result(self) -> AlignResult | None:
        """The _effective_ align result, which is either the one confirmed during operator takeover or the vision result."""
        if self.operator_align_result is not None:
            return self.operator_align_result
        return self.machine_align_result

    @property
    def aligned_part(self) -> AlignedPart | None:
        """The _effective_ aligned part, which is either the one manipulated during operator takeover or the vision result."""
        if self.takeover_state == TakeoverState.ALIGN:
            if self.adjusted_aligned_part is not None:
                return self.adjusted_aligned_part
            if self.aligned_part_at_takeover is not None:
                return self.aligned_part_at_takeover
        if is_ok(self.align_result):
            return self.align_result.value
        return None

    @property
    def detection_options(self) -> DetectionOptions:
        """The detection options to use for alignment, either adjusted by the operator or from the job part."""
        if (options := self.adjusted_detection_options) is not None:
            return options
        return DetectionOptions(
            size=self.part.size,
            light_sensitivity=self.part.light_sensitivity,
        )

    def _clear_align(self):
        self.machine_align_result = None
        self.operator_align_result = None
        self.adjusted_aligned_part = None
        self.aligned_part_at_takeover = None
        # NOTE: Keep adjusted_detection_options

    def start_aligning(self) -> tuple[job.Part, PlacementPose, DetectionOptions]:
        self.state = self.state.transition(
            (
                PlacementState.PICKED,
                PlacementState.ALIGN_FAILED,
                PlacementState.ALIGNED,
            ),
            PlacementState.ALIGNING,
        )

        self._clear_align()

        return self.part, self.pose, self.detection_options

    def finish_aligning(self, result: AlignResult) -> tuple[bool, bool]:
        self.state.assert_in(PlacementState.ALIGNING)
        self.machine_align_result = result
        self.align_count += 1
        self.adjusted_aligned_part = None
        self.aligned_part_at_takeover = None

        self._set_last_action(LastActionType.ALIGNED_PLACEMENT)

        match result:
            case Ok():
                self.state = PlacementState.ALIGNED

                modified_job = self._writeback_adjusted_detection_options_to_job()

                return True, modified_job

            case Err():
                self.state = PlacementState.ALIGN_FAILED
                return False, False

    def _writeback_adjusted_detection_options_to_job(self):
        if (options := self.adjusted_detection_options) is None:
            return False

        self.part.size = Vec2(options.diameter, options.diameter)
        self.part.light_sensitivity = options.light_sensitivity

        # Clear this, since self.detected_options should now read from the job part again, which should be
        # (effectively) the same.
        self.adjusted_detection_options = None

        return True

    def expect_takeover_align(self):
        self._expect_takeover(TakeoverState.ALIGN)

    def takeover_align(self, initial: AlignedPart):
        # NOTE: initial is required because takeover can happen after a failed align, which doesn't provide any
        # information about the position/pose of the part. It might make sense for us to have failed aligns also
        # provide the last pose attempted by vision.
        self.state.assert_in(
            PlacementState.ALIGNING,
            PlacementState.ALIGNED,
            PlacementState.ALIGN_FAILED,
        )

        self.operator_align_result = None
        self.aligned_part_at_takeover = initial
        self.adjusted_aligned_part = None

        self._enter_takeover(TakeoverState.ALIGN)

    def adjust_detection_options(self, options: DetectionOptions):
        self.expect_takeover_align()
        self.adjusted_detection_options = options

    def adjust_alignment(self, updated: AlignedPart):
        self.expect_takeover_align()
        self.adjusted_aligned_part = replace(updated, by=AlignedBy.OPERATOR)

    def confirm_aligned(self):
        # Using self.aligned_part will give us either:
        # - The adjusted aligned part, if the operator adjusted the alignment during takeover
        # - The aligned part at takeover, if the operator did not adjust the alignment during takeover
        # - The machine align result, if the operator did not adjust the alignment during takeover and the machine align succeeded
        # NOTE: Must be accessed before changing the state, since the aligned_part property checks the state to
        # determine whether to return the adjusted part or the part at takeover.
        confirmed: AlignedPart | None = self.aligned_part

        self.state = self.state.transition(
            ...,
            PlacementState.ALIGNED,
            (confirmed is not None, "must have an aligned part to confirm alignment"),
        )
        assert confirmed is not None

        self.operator_align_result = Ok(confirmed)

        # Clear this, since the adjusted aligned part is now reflected in the operator align result.
        self.adjusted_aligned_part = None

        self._set_last_action(LastActionType.ALIGNED_PLACEMENT)

        self._advance_takeover()

    def abandon_align(self):
        self.state = self.state.transition(
            ...,
            PlacementState.ALIGN_FAILED,
        )

        self.operator_align_result = Err(
            AlignError(
                message="abandoned by operator",
            )
        )

        self._clear_takeover()

    #
    # Placing
    #

    def start_placing(self) -> tuple[job.Part, AlignedPart, PlacementPose]:
        self.state = self.state.transition(
            (PlacementState.ALIGNED,),
            PlacementState.PLACING,
        )
        assert self.aligned_part is not None
        return self.part, self.aligned_part, self.job.pose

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
            msg = "can not cancel a placement that is not in progress"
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


class AlignedBy(StateEnum):
    MACHINE = enum.auto()
    OPERATOR = enum.auto()


@dataclass(kw_only=True, frozen=True, slots=True)
class AlignedPart:
    by: AlignedBy

    nozzle: str

    reference: Vec3
    """The part alignment reference (bottom camera) position."""

    position: Vec3
    """The absolute position of the machine's *head* when alignment was captured."""

    rotation: Angle
    """The absolute rotation of the nozzle"""

    detection_options: DetectionOptions | None = None
    """The detection options used for this alignment, if any were specified."""

    image: ImageOrRef | None = None

    @property
    def offset(self) -> Vec3:
        """The offset from the machine's head to the part's center."""
        return self.reference - self.position

    def with_image_ref(self, image_ref: ImageRef) -> AlignedPart:
        return replace(
            self,
            image=image_ref,
        )

    def equivalent_to(self, other: AlignedPart) -> bool:
        return (
            self.nozzle == other.nozzle
            and self.reference == other.reference
            and self.position == other.position
            and self.rotation == other.rotation
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class AlignError:
    message: str
    image: ImageOrRef | None = None
    error: Exception | None = None

    def with_image_ref(self, image_ref: ImageRef) -> AlignError:
        return replace(
            self,
            image=image_ref,
        )


type AlignResult = Result[AlignedPart, AlignError]
