# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.geometry import Angle, Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.result import Err, Ok, Result
from glimmer.common.statemachine import InvalidStateError, StateEnum
from glimmer.dogfood.app import feeders, job
from glimmer.pnp.placement_pose import PlacementPose
from glimmer.vision.timeline import ImageOrSupportsToImage


class State(StateEnum):
    NOT_STARTED = enum.auto()
    IN_PROGRESS = enum.auto()
    DONE = enum.auto()


class Outcome(StateEnum):
    CANCELLED = enum.auto()
    PARTIALLY_COMPLETED = enum.auto()
    COMPLETED = enum.auto()


@dataclass(kw_only=True, slots=True, repr=False)
class Flight:
    job: Final[job.Job]
    boards: dict[str, Board] = field(default_factory=dict, repr=False)

    state: State = field(init=False, default=State.NOT_STARTED)
    outcome: Outcome | None = field(init=False, default=None)

    def __post_init__(self):
        for job_board in self.job.enabled_boards:
            Board(flight=self, job=job_board)

    @property
    def current_board(self) -> Board | None:
        if self.state != State.IN_PROGRESS:
            return None

        for board in self.boards.values():
            if not board.is_done:
                return board

        return None

    @property
    def expect_current_board(self) -> Board:
        if not (board := self.current_board):
            msg = "expected current board to be non-none"
            raise InvalidStateError(msg)
        return board

    @property
    def current_placement(self) -> Placement | None:
        board = self.current_board
        if board is None:
            return None

        return board.current_placement

    @property
    def expect_current_placement(self) -> Placement:
        if not (placement := self.current_placement):
            msg = "expected current placement to be non-none"
            raise InvalidStateError(msg)
        return placement

    @property
    def is_done(self) -> bool:
        return self.state == State.DONE

    @property
    def is_all_boards_done(self) -> bool:
        return all(board.is_done for board in self.boards.values())

    @property
    def is_finishable(self) -> bool:
        return self.state == State.IN_PROGRESS and self.is_all_boards_done

    def start(self):
        self.state = self.state.transition(State.NOT_STARTED, State.IN_PROGRESS)

    def cancel(self) -> bool:
        if self.is_done:
            return False

        self.state = State.DONE
        self.outcome = Outcome.CANCELLED

        for board in self.boards.values():
            board.cancel()

        return True

    def finish(self):
        self.state = self.state.transition(
            State.IN_PROGRESS,
            State.DONE,
            (self.is_all_boards_done, "all boards must be done to finish flight"),
        )

        self.outcome = (
            Outcome.COMPLETED
            if all(board.outcome == BoardOutcome.COMPLETED for board in self.boards.values())
            else Outcome.PARTIALLY_COMPLETED
        )


class BoardState(StateEnum):
    NOT_STARTED = enum.auto()
    IN_PROGRESS = enum.auto()
    DONE = enum.auto()


class BoardOutcome(StateEnum):
    CANCELLED = enum.auto()
    PARTIALLY_COMPLETED = enum.auto()
    COMPLETED = enum.auto()


@dataclass(kw_only=True, slots=True, repr=False)
class Board:
    flight: Final[Flight]
    job: Final[job.Board]

    placements: dict[str, Placement] = field(default_factory=dict, repr=False)

    state: BoardState = field(init=False, default=BoardState.NOT_STARTED)
    outcome: BoardOutcome | None = field(init=False, default=None)

    def __post_init__(self):
        self.flight.boards[self.job.name] = self

        for job_placement in self.job.placeable_placements:
            Placement(flight=self.flight, board=self, job=job_placement)

    @property
    def is_done(self) -> bool:
        return self.state == BoardState.DONE

    @property
    def is_all_placements_done(self) -> bool:
        return all(placement.is_done for placement in self.placements.values())

    @property
    def is_finishable(self) -> bool:
        return self.state == BoardState.IN_PROGRESS and self.is_all_placements_done

    @property
    def current_placement(self) -> Placement | None:
        if self.state != BoardState.IN_PROGRESS:
            return None

        for placement in self.placements.values():
            if not placement.is_done:
                return placement

        return None

    def start(self):
        self.state = self.state.transition(BoardState.NOT_STARTED, BoardState.IN_PROGRESS)

    def finish(self):
        self.state = self.state.transition(
            BoardState.IN_PROGRESS,
            BoardState.DONE,
            (self.is_all_placements_done, "all placements must be done to complete board"),
        )

        self.outcome = (
            BoardOutcome.COMPLETED
            if all(placement.was_placed for placement in self.placements.values())
            else BoardOutcome.PARTIALLY_COMPLETED
        )

    def cancel(self) -> bool:
        if self.is_done:
            return False

        self.state = BoardState.DONE
        self.outcome = BoardOutcome.CANCELLED

        for placement in self.placements.values():
            placement.cancel()

        return True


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

    def finish(self):
        self.state = self.state.transition(
            PlacementState.PLACED,
            PlacementState.DONE,
        )
        self.outcome = PlacementOutcome.PLACED

    def fail(self, reason: FailedReason):
        self.state = self.state.transition(
            ...,
            PlacementState.DONE,
            (not self.is_done, "can not mark already done placement as failed"),
        )
        self.outcome = PlacementOutcome.FAILED
        self.failed_reason = reason

    def cancel(self) -> bool:
        if self.is_done:
            return False

        self.state = PlacementState.DONE
        self.outcome = PlacementOutcome.CANCELLED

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

    # TODO: This needed to be handled carefully, since jobs with many placements will accumulate a lot of image data,
    # leading to OOM. Eventually an `ImageSurrogate` type should be used instead.
    image: ImageOrSupportsToImage | None = None

    @property
    def offset(self) -> Vec3:
        """The offset from the machine's head to the part's center."""
        return self.reference - self.position

    def with_position_and_rotation(self, position: Vec2 | Vec3, rotation: Angle) -> AlignedPart:
        if isinstance(position, Vec2):
            position = Vec3(position, self.position.z)

        return AlignedPart(
            source=self.source,
            nozzle=self.nozzle,
            reference=self.reference,
            position=position,
            rotation=rotation,
            detection_options=self.detection_options,
            image=self.image,
        )


@dataclass(frozen=True, slots=True, kw_only=True)
class AlignError:
    message: str
    # TODO: Handle images within align errors as well, since those can also accumulate.
    image: ImageOrSupportsToImage | None = None
    error: Exception | None = None


type AlignResult = Result[AlignedPart, AlignError]
