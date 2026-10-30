# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING, Final, Literal, Self

from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.common.result import Result, is_ok
from glimmer.common.statemachine import InvalidStateError, StateEnum
from glimmer.dogfood.app import job
from glimmer.dogfood.app.feeders import FeedInfo
from glimmer.dogfood.app.managed_images import ImageOrRef, ImageRef
from glimmer.pnp.placement_pose import PlacementPose

from .timespan import Timespan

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


type FailedReason = Literal[
    PlacementState.FEED_FAILED,
    PlacementState.PICK_FAILED,
    PlacementState.ALIGN_FAILED,
]


class PlacementOutcome(StateEnum):
    PLACED = enum.auto()

    SKIPPED = enum.auto()
    """The operator chose to skip this placement before it was started."""

    CANCELLED = enum.auto()
    """The operator chose to cancel this placement after it was started."""

    FAILED = enum.auto()
    """The placement failed, see `failed_reason` for details."""


@dataclass(kw_only=True, slots=True, repr=False)
class Placement:
    flight: Final[Flight]
    board: Final[Board]
    job: Final[job.Placement]

    state: PlacementState = field(init=False, default=PlacementState.NOT_STARTED)
    outcome: PlacementOutcome | None = field(init=False, default=None)

    # NOTE: This object keeps a lot of state related to specific phases, so most non-init properties are organized
    # alongside the relevant phase methods for clarity. This class can be conceptualized as somewhat hierarchical state
    # machine, with five major phases (feeding, picking, aligning, placing, and discarding), each with their own
    # sub-state and relevant data, as well as a takeover metastate, and finalizers.

    timespan: Timespan | None = field(init=False, default=None)
    """Overall timespan of the placement, from its start to its completion, failure, or cancellation.

    If the placement is reset, this timespan will be cleared and a new one will be created when the placement is started
    again.
    """

    def __post_init__(self):
        self.board.placements[self.name] = self
        # NOTE: Cache placement pose here to avoid the overhead in recalculating it every time it's accessed, it should
        # not change during the flight.
        self.destination_pose = self.job.pose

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

    #
    # Pause points
    #

    @property
    def can_pause_after_feed(self) -> bool:
        if self.is_done:
            return False
        return self.feed_result is None

    @property
    def can_pause_after_pick(self) -> bool:
        if self.is_done:
            return False
        return self.pick_result is None

    @property
    def can_pause_after_align(self) -> bool:
        if self.is_done:
            return False
        return self.align_result is None

    #
    # Takeover
    #

    takeover_state: TakeoverState | None = field(init=False, default=None)
    takeover_reason: TakeoverState | None = field(init=False, default=None)
    # NOTE: We keep takeover_reason and takeover_state separate to allow us to move through multiple takeover states
    # during a single takeover (e.g. feed -> pick -> align) while still being able to know the original reason for
    # the takeover.

    def clear_takeover(self):
        self.takeover_reason = None
        self.takeover_state = None

    def expect_takeover(self, state: TakeoverState):
        if self.takeover_state != state:
            msg = f"not in {state.value} takeover"
            raise InvalidStateError(msg)

    #
    # Feeding
    #

    feed_count: int = field(init=False, default=0)
    feeder_name: str | None = field(init=False, default=None)
    """The name of the feeder that will be used to feed the part.

    NOTE: This is set when `start_feeding` is called. This is separate from `feed_result`, which is only set after
    `finish_feeding` is called.
    """
    machine_feed_result: FeedResult | None = field(init=False, default=None)
    operator_feed_result: FeedResult | None = field(init=False, default=None)
    feed_timespan: Timespan | None = field(init=False, default=None)

    @property
    def feed_result(self) -> FeedResult | None:
        """The effective feed result, which is either the operator's takeover result or the machine's feed result."""
        if self.operator_feed_result is not None:
            return self.operator_feed_result
        return self.machine_feed_result

    @property
    def feed_info(self) -> FeedInfo | None:
        if is_ok(self.feed_result):
            return self.feed_result.value
        return None

    def clear_feed(self):
        self.machine_feed_result = None
        self.operator_feed_result = None
        self.feeder_name = None
        self.feed_timespan = None

    def expect_takeover_feed(self):
        self.expect_takeover(TakeoverState.FEED)

    #
    # Picking
    #

    pick_count: int = field(init=False, default=0)
    machine_pick_result: PickResult | None = field(init=False, default=None)
    operator_pick_result: PickResult | None = field(init=False, default=None)
    adjusted_pick_position: Vec3 | None = field(init=False, default=None)
    pick_timespan: Timespan | None = field(init=False, default=None)

    @property
    def pick_position(self) -> Vec3 | None:
        if (pos := self.adjusted_pick_position) is not None:
            return pos
        if is_ok(self.pick_result):
            return self.pick_result.value.position
        if (part := self.feed_info) is not None:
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

    def clear_pick(self, *, clear_pick_position: bool):
        self.machine_pick_result = None
        self.operator_pick_result = None
        self.pick_timespan = None

        if clear_pick_position:
            self.adjusted_pick_position = None

    def expect_takeover_pick(self):
        self.expect_takeover(TakeoverState.PICK)

    #
    # Aligning
    #

    destination_pose: PlacementPose = field(init=False)
    target_part_pose: TargetPartPose | None = field(init=False, default=None)

    machine_align_count: int = field(init=False, default=0)
    machine_align_result: MachineAlignResult | None = field(init=False, default=None)

    last_part_pose: PartPose | None = field(init=False, default=None)
    """The part pose from the last align attempt, used to determine if the operator has made adjustments during takeover."""

    adjusted_part_pose: PartPose | None = field(init=False, default=None)
    adjusted_detection_options: DetectionOptions | None = field(init=False, default=None)

    operator_align_result: AlignResult | None = field(init=False, default=None)

    align_timespan: Timespan | None = field(init=False, default=None)

    def clear_align(self):
        self.machine_align_result = None
        self.operator_align_result = None
        self.adjusted_part_pose = None
        self.last_part_pose = None
        self.align_timespan = None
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

    def expect_target_part_pose(self) -> TargetPartPose:
        if self.target_part_pose is None:
            msg = "target_part_pose is not set"
            raise InvalidStateError(msg)
        return self.target_part_pose

    def expect_takeover_align(self):
        self.expect_takeover(TakeoverState.ALIGN)

    #
    # Discarding
    #

    discard_count: int = field(init=False, default=0)

    @property
    def is_discardable(self) -> bool:
        return self.state in DISCARDABLE_STATES

    #
    # Finalizers: cancel, skip, fail, and finish
    #

    @property
    def is_cancellable(self) -> bool:
        return self.state not in (PlacementState.NOT_STARTED, PlacementState.DONE)

    @property
    def is_skippable(self) -> bool:
        return self.state == PlacementState.NOT_STARTED

    reset_count: int = field(init=False, default=0)

    failed_reason: FailedReason | None = field(init=False, default=None)


class FeedFailedReason(StateEnum):
    UNKNOWN = enum.auto()
    OPERATOR = enum.auto()
    FEEDER = enum.auto()


# TODO: Just use FeederError from feeders, move the reason either into the placement model or into a higher-level
# wrapper. Do the same for PickError and AlignError.
@dataclass(frozen=True, slots=True, kw_only=True)
class FeedError:
    message: str
    reason: FeedFailedReason = FeedFailedReason.UNKNOWN
    error: Exception | None = field(default=None, hash=False)


type FeedResult = Result[FeedInfo, FeedError]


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
    error: Exception | None = field(default=None, hash=False)


type PickResult = Result[PickedPart, PickError]


@dataclass(kw_only=True, frozen=True, slots=True)
class ConfirmPickedResult:
    continue_to_align: bool
    feeder_name: str
    updated_pick_position: Vec3 | None

    @property
    def has_job_updates(self) -> bool:
        return self.updated_pick_position is not None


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
    """The nozzle to use, from `FeedInfo.nozzle` / `Part.nozzle`"""

    part_thickness: float
    """The part thickness, from `Part.thickness`, used to determine the correct placement height and to
    adjust the nozzle Z to keep the part in focus."""

    destination_rotation: Angle
    """The final world rotation of the placement, from `PlacementPose.world_rotation`"""

    initial_rotation: Angle
    """The initial rotation of the part when picked, copied from `FeedInfo.initial_rotation`."""

    @property
    def estimated_nozzle_rotation(self) -> Angle:
        """The estimated nozzle rotation needed to achieve the target world rotation, based on the initial rotation of
        the part when picked and the intended world rotation."""
        return -self.initial_rotation + self.destination_rotation

    @classmethod
    def create(cls, part: job.Part, feed_info: FeedInfo, destination: PlacementPose) -> Self:
        return cls(
            nozzle=feed_info.nozzle,
            part_thickness=part.thickness,
            destination_rotation=destination.world_rotation,
            initial_rotation=feed_info.initial_rotation,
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

    def with_offset_and_rotation(self, offset: Vec2, rotation: Angle) -> PartPose:
        """Returns a new PartPose with the given offset from head and nozzle rotation. Mainly used for tests."""

        delta = offset - self.offset_from_reference.xy

        pose = PartPose(
            target=self.target,
            reference_position=self.reference_position,
            head_position=self.head_position + delta,
            nozzle_position=self.nozzle_position + delta,
            nozzle_rotation=rotation,
        )

        assert pose.offset_from_reference.xy == offset

        return pose


class AlignedBy(StateEnum):
    MACHINE = enum.auto()
    OPERATOR = enum.auto()


@dataclass(kw_only=True, frozen=True, slots=True)
class MachineAlignedPart:
    by: Final[AlignedBy] = field(init=False, default=AlignedBy.MACHINE)
    pose: PartPose
    detection_options: DetectionOptions
    original_image: ImageOrRef | None = None
    annotated_image: ImageOrRef | None = None

    def with_image_refs(self, original: ImageRef | None, annotated: ImageRef | None) -> Self:
        return replace(
            self,
            original_image=original,
            annotated_image=annotated,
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
    original_image: ImageOrRef | None = None
    annotated_image: ImageOrRef | None = None
    error: Exception | None = field(default=None, hash=False)

    def with_image_refs(self, original: ImageRef | None, annotated: ImageRef | None) -> Self:
        return replace(
            self,
            original_image=original,
            annotated_image=annotated,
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
    updated_detection_options: DetectionOptions | None

    @property
    def has_job_updates(self) -> bool:
        return self.updated_detection_options is not None
