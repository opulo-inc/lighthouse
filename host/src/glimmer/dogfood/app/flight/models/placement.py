# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Final

from glimmer.common.geometry import Angle, Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.result import Err, Ok, Result
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app import feeders, job
from glimmer.dogfood.app.managed_images import ImageOrRef, ImageRef
from glimmer.pnp.placement_pose import PlacementPose

from .last_action import LastAction, LastActionType

if TYPE_CHECKING:
    from .board import Board
    from .flight import Flight


class PlacementState(StateEnum):
    NOT_STARTED = enum.auto()
    STARTED = enum.auto()
    FEEDING = enum.auto()
    FEED_FAILED = enum.auto()
    FED = enum.auto()
    PICKING = enum.auto()
    PICK_FAILED = enum.auto()
    PICKED = enum.auto()
    ALIGNING = enum.auto()
    ALIGN_FAILED = enum.auto()
    ALIGN_REVIEW = enum.auto()
    ALIGNED = enum.auto()
    PLACING = enum.auto()
    PLACED = enum.auto()
    DISCARDING = enum.auto()
    DISCARDED = enum.auto()
    DONE = enum.auto()


FEEDABLE_STATES = {
    PlacementState.STARTED,
    PlacementState.FEED_FAILED,
    # NOTE: Fed is allowed to enable the operator to retry a feed that fails in a way that isn't knowable to
    # the application.
    PlacementState.FED,
    PlacementState.DISCARDED,
    PlacementState.PICK_FAILED,
    # NOTE: Once in `PICKED`, the operator must use either discard or mark_pick_failed to be able to re-feed, since there
    # *might* be a part on the nozzle.
}
PICKABLE_STATES = {
    PlacementState.FED,
    PlacementState.PICK_FAILED,
    # NOTE: Like with is_feedable, the operator must use discard or mark_pick_failed to be able to re-feed
}
PICKED_STATES = {
    PlacementState.PICK_FAILED,
    PlacementState.PICKED,
    PlacementState.ALIGN_FAILED,
    PlacementState.ALIGNED,
}
ALIGNABLE_STATES = {
    PlacementState.PICKED,
    PlacementState.ALIGN_FAILED,
    PlacementState.ALIGNED,
    PlacementState.ALIGN_REVIEW,
}
PLACEABLE_STATES = {
    PlacementState.ALIGNED,
    PlacementState.ALIGN_REVIEW,
}
DISCARDABLE_STATES = {
    PlacementState.PICKED,
    PlacementState.PICK_FAILED,
    PlacementState.ALIGN_FAILED,
    PlacementState.ALIGNED,
}


class FailedReason(StateEnum):
    FEED = enum.auto()
    PICK = enum.auto()
    ALIGN = enum.auto()
    OPERATOR = enum.auto()


class PlacementOutcome(StateEnum):
    PLACED = enum.auto()
    CANCELLED = enum.auto()
    FAILED = enum.auto()


@dataclass(kw_only=True, slots=True, repr=False)
class Placement:
    flight: Final[Flight]
    board: Final[Board]
    job: Final[job.Placement]

    state: PlacementState = field(init=False, default=PlacementState.NOT_STARTED)
    outcome: PlacementOutcome | None = field(init=False, default=None)

    pose: PlacementPose = field(init=False)

    feeder_name: str | None = field(init=False, default=None)
    feed_result: feeders.FeedResult | None = field(init=False, default=None)
    fed_part: feeders.FedPart | None = field(init=False, default=None)
    feed_count: int = field(init=False, default=0)

    adjusted_pick_position: Vec3 | None = field(init=False, default=None)
    pick_result: PickResult | None = field(init=False, default=None)
    pick_count: int = field(init=False, default=0)

    adjusted_detection_options: DetectionOptions | None = field(init=False, default=None)
    align_result: AlignResult | None = field(init=False, default=None)
    aligned_part: AlignedPart | None = field(init=False, default=None)
    align_count: int = field(init=False, default=0)

    discard_count: int = field(init=False, default=0)
    failed_reason: FailedReason | None = field(init=False, default=None)

    def __post_init__(self):
        self.board.placements[self.job.name] = self
        # NOTE: Cache placement pose here to avoid the overhead in recalculating it every time it's accessed, it should
        # not change during the flight.
        self.pose = self.job.pose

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

    @property
    def is_discardable(self) -> bool:
        return self.state in DISCARDABLE_STATES

    @property
    def is_feedable(self) -> bool:
        return self.state in FEEDABLE_STATES

    @property
    def is_pickable(self) -> bool:
        return self.state in PICKABLE_STATES

    @property
    def is_alignable(self) -> bool:
        return self.state in ALIGNABLE_STATES

    def start(self):
        self.state = self.state.transition(
            PlacementState.NOT_STARTED,
            PlacementState.STARTED,
        )
        self.outcome = None
        self.flight.last_action = LastAction(
            type=LastActionType.STARTED_PLACEMENT,
            board=self.board,
            placement=self,
        )

    def start_feeding(self, feeder_name: str):
        self.state = self.state.transition(
            FEEDABLE_STATES,
            PlacementState.FEEDING,
        )
        self.feeder_name = feeder_name
        self.feed_result = None
        self.fed_part = None

    def finish_feeding(self, result: feeders.FeedResult) -> bool:
        self.state.assert_in(PlacementState.FEEDING)
        self.feed_result = result
        self.feed_count += 1

        self.flight.last_action = LastAction(
            type=LastActionType.FED_PLACEMENT,
            board=self.board,
            placement=self,
        )

        match result:
            case Ok(fed_part):
                self.fed_part = fed_part
                self.state = PlacementState.FED
                return True

            case Err():
                self.state = PlacementState.FEED_FAILED
                return False

    @property
    def pick_position(self) -> Vec3 | None:
        if (pos := self.adjusted_pick_position) is not None:
            return pos
        if (part := self.fed_part) is not None:
            return part.pick_position
        return None

    def adjust_pick_position(self, position: Vec3):
        self.state.assert_in(*PICKABLE_STATES)
        self.adjusted_pick_position = position

    def start_picking(self) -> tuple[job.Part, feeders.FedPart, Vec3]:
        self.state = self.state.transition(
            PICKABLE_STATES,
            PlacementState.PICKING,
        )
        self.pick_result = None

        assert self.fed_part is not None
        position = self.pick_position
        assert position is not None

        return self.part, self.fed_part, position

    def finish_picking(self, result: PickResult) -> bool:
        self.state.assert_in(PlacementState.PICKING)
        self.pick_result = result
        self.pick_count += 1

        self.flight.last_action = LastAction(
            type=LastActionType.PICKED_PLACEMENT,
            board=self.board,
            placement=self,
        )

        match result:
            case Ok():
                self.state = PlacementState.PICKED
                return True

            case Err():
                self.state = PlacementState.PICK_FAILED
                return False

    def mark_pick_failed(self):
        """
        Mark an otherwise successful pick as failed.

        Called by operator action when the pick attempt failed and there is definitely no part on the nozzle. This is
        distinct from discard, where there might be a part that needs to be removed.
        """
        self.state = self.state.transition(
            PICKED_STATES,
            PlacementState.PICK_FAILED,
        )

        self.pick_result = Err(
            PickError(
                message="marked as failed by operator",
                reason=PickFailedReason.OPERATOR,
            )
        )

    @property
    def detection_options(self) -> DetectionOptions:
        if (options := self.adjusted_detection_options) is not None:
            return options
        return DetectionOptions(
            size=self.part.size,
            light_sensitivity=self.part.light_sensitivity,
        )

    def adjust_detection_options(self, options: DetectionOptions):
        self.adjusted_detection_options = options

    def start_aligning(self) -> tuple[job.Part, PlacementPose, DetectionOptions]:
        self.state = self.state.transition(
            ALIGNABLE_STATES,
            PlacementState.ALIGNING,
        )

        self.aligned_part = None
        part = self.part
        pose = self.job.pose

        return part, pose, self.detection_options

    def finish_aligning(self, result: AlignResult):
        self.state.assert_in(PlacementState.ALIGNING)
        self.align_result = result
        self.align_count += 1

        self.flight.last_action = LastAction(
            type=LastActionType.ALIGNED_PLACEMENT,
            board=self.board,
            placement=self,
        )

        match result:
            case Ok(aligned_part):
                self.aligned_part = aligned_part
                self.state = PlacementState.ALIGNED
                return True

            case Err():
                self.state = PlacementState.ALIGN_FAILED
                return False

    def review_align(self, initial: AlignedPart):
        self.state = self.state.transition(
            ALIGNABLE_STATES,
            PlacementState.ALIGN_REVIEW,
        )
        self.aligned_part = initial

    def adjust_alignment(self, updated: AlignedPart):
        self.state.assert_in(PlacementState.ALIGN_REVIEW)
        self.aligned_part = updated

    def confirm_aligned(self):
        self.state = self.state.transition(
            PlacementState.ALIGN_REVIEW,
            PlacementState.ALIGNED,
        )
        assert self.aligned_part is not None
        self.align_result = Ok(self.aligned_part)

        self.flight.last_action = LastAction(
            type=LastActionType.ALIGNED_PLACEMENT,
            board=self.board,
            placement=self,
        )

    def start_placing(self) -> tuple[job.Part, AlignedPart, PlacementPose]:
        self.state = self.state.transition(
            PLACEABLE_STATES,
            PlacementState.PLACING,
        )
        assert self.aligned_part is not None
        return self.part, self.aligned_part, self.job.pose

    def finish_placing(self):
        self.state.assert_in(PlacementState.PLACING)
        self.state = PlacementState.PLACED
        self.flight.last_action = LastAction(
            type=LastActionType.PLACED_PLACEMENT,
            board=self.board,
            placement=self,
        )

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
        self.flight.last_action = LastAction(
            type=LastActionType.DISCARDED_PLACEMENT,
            board=self.board,
            placement=self,
        )

    def finish(self):
        self.state = self.state.transition(
            PlacementState.PLACED,
            PlacementState.DONE,
        )
        self.outcome = PlacementOutcome.PLACED
        self.flight.last_action = LastAction(
            type=LastActionType.FINISHED_PLACEMENT,
            board=self.board,
            placement=self,
        )

    def fail(self, reason: FailedReason):
        self.state = self.state.transition(
            ...,
            PlacementState.DONE,
            (not self.is_done, "can not mark already done placement as failed"),
        )
        self.outcome = PlacementOutcome.FAILED
        self.failed_reason = reason
        self.flight.last_action = LastAction(
            type=LastActionType.FAILED_PLACEMENT,
            board=self.board,
            placement=self,
        )

    def cancel(self) -> bool:
        if self.is_done:
            return False

        self.state = PlacementState.DONE
        self.outcome = PlacementOutcome.CANCELLED
        self.flight.last_action = LastAction(
            type=LastActionType.CANCELLED_PLACEMENT,
            board=self.board,
            placement=self,
        )

        return True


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


type PickResult = Result[None, PickError]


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


class AlignedPartSource(StateEnum):
    OPERATOR = enum.auto()
    VISUAL = enum.auto()


@dataclass(kw_only=True, frozen=True, slots=True)
class AlignedPart:
    source: AlignedPartSource = AlignedPartSource.OPERATOR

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
