# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from contextlib import contextmanager, suppress
from dataclasses import dataclass
from typing import Final

from loglady import CapturedException

from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.common.result import Result, map_either
from glimmer.common.schema import Schema, cached_converter, exception_to_schema
from glimmer.dogfood.app import feeders, job
from glimmer.dogfood.app.managed_images import ImageOrRef, ImageRef
from glimmer.dogfood.app.service_context import IServiceContext
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store import DoesNotExistError
from glimmer.pnp.placement_pose import PlacementPose as PNPPlacementPose

from . import autopilot as ap
from . import model as m
from .service import IReadOnlyService, Service


@rpc.controller(prefix="flight")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    ctx: Final[IServiceContext[Service]]
    ro_ctx: Final[IServiceContext[IReadOnlyService]]
    ap_ctx: Final[IServiceContext[ap.Autopilot]]
    ro_ap_ctx: Final[IServiceContext[ap.IReadOnlyAutopilot]]

    # TODO: It eventually makes sense to split autopilot and flight service into separate RPC controllers which would
    # simplify all of this logic involved in plucking both autopilot and flight state.
    def _get_both(
        self,
        *,
        flight: m.Flight | None = None,
        ap_state: ap.AutopilotState | None = None,
    ):
        if ap_state is None:
            with self.ro_ap_ctx() as ap:
                ap_state = ap.state

        if flight is None:
            with self.ro_ctx() as svc, suppress(DoesNotExistError):
                flight = svc.get()

        return flight, ap_state

    @rpc.notifier
    @contextmanager
    def changed(self, notify):
        def handle(*, flight: m.Flight | None = None, ap_state: ap.AutopilotState | None = None):
            flight, ap_state = self._get_both(flight=flight, ap_state=ap_state)
            notify(Flight.from_model(flight, autopilot_state=ap_state))

        def handle_autopilot_state_changed(state):
            handle(ap_state=state)

        def handle_flight_changed(flight):
            handle(flight=flight)

        with self.ro_ctx() as svc:
            on_changed = svc.on_changed

        with self.ro_ap_ctx() as ap:
            on_state_changed = ap.on_state_changed

        with on_state_changed(handle_autopilot_state_changed), on_changed(handle_flight_changed):
            yield

    @rpc.method
    async def get(self) -> Flight | None:
        flight, ap_state = self._get_both()
        return Flight.from_model(flight, autopilot_state=ap_state)

    @rpc.method
    async def get_placement(self, *, board_name: str, placement_name: str) -> Placement | None:
        with self.ro_ctx() as svc:
            board = svc.get().boards.get(board_name)
            if board is None:
                return None

            placement = board.placements.get(placement_name)
            if placement is None:
                return None

        return Placement.from_model(placement)

    #
    # Autopilot
    #

    @rpc.method
    def pause(self):
        with self.ap_ctx() as ap:
            ap.pause(wait=False)

    @rpc.method
    def resume(self):
        with self.ap_ctx() as ap:
            ap.resume()

    @rpc.method
    def add_pause_point(
        self,
        *,
        pause_point: m.PausePoint,
    ):
        with self.ctx() as svc:
            svc.add_pause_point(pause_point)

    @rpc.method
    def remove_pause_point(
        self,
        *,
        pause_point: m.PausePoint,
    ):
        with self.ctx() as svc:
            svc.remove_pause_point(pause_point)

    @rpc.method
    def set_pause_on_fail(self, *, enabled: bool):
        with self.ctx() as svc:
            svc.set_pause_on_fail(enabled=enabled)

    #
    # Operator actions
    #

    @rpc.method
    def advance(self) -> LastAction | None:
        with self.ctx() as svc:
            flight = svc.advance()
        return LastAction.from_model(flight.last_action)

    @rpc.method
    def cancel(self) -> Flight | None:
        with self.ctx() as svc:
            flight = svc.cancel()
        flight, ap_state = self._get_both(flight=flight)
        return Flight.from_model(flight, autopilot_state=ap_state)

    @rpc.method
    def cancel_board(self) -> Board | None:
        with self.ctx() as svc:
            board = svc.cancel_board()
        return Board.from_model(board) if board else None

    @rpc.method
    def cancel_placement(self) -> Placement | None:
        with self.ctx() as svc:
            placement = svc.cancel_placement()
        return Placement.from_model(placement) if placement else None

    @rpc.method
    def skip_board(self, *, board_name: str) -> Board:
        with self.ctx() as svc:
            board = svc.skip_board(board_name=board_name)
        return Board.from_model(board)

    @rpc.method
    def skip_placement(self, *, board_name: str, placement_name: str) -> Placement:
        with self.ctx() as svc:
            placement = svc.skip_placement(
                board_name=board_name,
                placement_name=placement_name,
            )
        return Placement.from_model(placement)

    @rpc.method
    def reset_board(self, *, board_name: str) -> Board:
        with self.ctx() as svc:
            board = svc.reset_board(board_name=board_name)
        return Board.from_model(board)

    @rpc.method
    def reset_placement(self, *, board_name: str, placement_name: str) -> Placement:
        with self.ctx() as svc:
            placement = svc.reset_placement(
                board_name=board_name,
                placement_name=placement_name,
            )
        return Placement.from_model(placement)

    #
    # Operator-in-the-loop / takeover actions
    #

    #
    # Feeding
    #

    @rpc.method
    def retry_feed(self) -> Placement:
        with self.ctx() as svc:
            placement = svc.retry_feed()
        return Placement.from_model(placement)

    @rpc.method
    def takeover_feed(self) -> Placement:
        with self.ctx() as svc:
            placement = svc.takeover_feed()
        return Placement.from_model(placement)

    @rpc.method
    def confirm_fed(self) -> Placement:
        with self.ctx() as svc:
            placement = svc.confirm_fed()
        return Placement.from_model(placement)

    @rpc.method
    def abandon_feed(self) -> Placement:
        with self.ctx() as svc:
            placement = svc.abandon_feed()
        return Placement.from_model(placement)

    #
    # Picking
    #

    @rpc.method
    def retry_pick(self) -> Placement:
        with self.ctx() as svc:
            placement = svc.retry_pick()
        return Placement.from_model(placement)

    @rpc.method
    def takeover_pick(self) -> Placement:
        with self.ctx() as svc:
            placement = svc.takeover_pick()
        return Placement.from_model(placement)

    @rpc.method
    def confirm_picked(self) -> Placement:
        with self.ctx() as svc:
            placement = svc.confirm_picked()
        return Placement.from_model(placement)

    @rpc.method
    def abandon_pick(self) -> Placement:
        with self.ctx() as svc:
            placement = svc.abandon_pick()
        return Placement.from_model(placement)

    @rpc.method
    def adjust_pick_position(self, *, position: Vec3) -> Placement:
        with self.ctx() as svc:
            placement = svc.adjust_pick_position(position=position)
        return Placement.from_model(placement)

    @rpc.method
    def move_to_initial_pick_position(self) -> Placement:
        with self.ctx() as svc:
            placement = svc.move_to_initial_pick_position()
        return Placement.from_model(placement)

    @rpc.method
    def enable_vacuum(self) -> Placement:
        with self.ctx() as svc:
            placement = svc.enable_vacuum()
        return Placement.from_model(placement)

    @rpc.method
    def disable_vacuum(self) -> Placement:
        with self.ctx() as svc:
            placement = svc.disable_vacuum()
        return Placement.from_model(placement)

    @rpc.method
    def discard(self) -> Placement:
        with self.ctx() as svc:
            placement = svc.discard()
        return Placement.from_model(placement)

    #
    # Aligning
    #

    @rpc.method
    def retry_align(self) -> Placement:
        with self.ctx() as svc:
            placement = svc.retry_align()
        return Placement.from_model(placement)

    @rpc.method
    def takeover_align(self) -> Placement:
        with self.ctx() as svc:
            placement = svc.takeover_align()
        return Placement.from_model(placement)

    @rpc.method
    def confirm_aligned(self) -> Placement:
        with self.ctx() as svc:
            placement = svc.confirm_aligned()
        return Placement.from_model(placement)

    @rpc.method
    def abandon_align(self) -> Placement:
        with self.ctx() as svc:
            placement = svc.abandon_align()
        return Placement.from_model(placement)

    @rpc.method
    def adjust_detection_options(self, *, options: DetectionOptions) -> Placement:
        with self.ctx() as svc:
            placement = svc.adjust_detection_options(options=options.to_model())
        return Placement.from_model(placement)

    @rpc.method
    def adjust_part_pose(self, *, offset: Vec2, rotation: Angle) -> Placement:
        with self.ctx() as svc:
            placement = svc.adjust_part_pose(
                offset=offset,
                rotation=rotation,
            )
        return Placement.from_model(placement)


class Timespan(Schema, frozen=True):
    start_ms: int
    end_ms: int | None = None
    duration_ms: int | None = None

    @classmethod
    def from_model(cls, timespan: m.Timespan | None):
        if timespan is None:
            return None
        return cls(
            start_ms=timespan.start_ms,
            end_ms=timespan.end_ms,
            duration_ms=timespan.duration_ms,
        )


class Flight(Schema, frozen=True):
    autopilot_state: ap.AutopilotState

    state: m.State
    outcome: m.Outcome | None
    timespan: Timespan | None
    last_action: LastAction | None
    next_action: NextAction | None

    boards: Sequence[Board]
    current_board: str | None
    current_board_state: m.BoardState | None

    current_placement: Placement | None

    pause_points: Sequence[m.PausePoint]
    pause_on_fail: bool
    paused_on: PausedOn | None

    total_placements: int
    completed_placements: int

    @classmethod
    def from_model(cls, flight: m.Flight | None, autopilot_state: ap.AutopilotState):
        if flight is None:
            return None

        current_board = flight.current_board
        current_placement = flight.current_placement

        return cls(
            autopilot_state=autopilot_state,
            state=flight.state,
            outcome=flight.outcome,
            timespan=Timespan.from_model(flight.timespan),
            last_action=LastAction.from_model(flight.last_action) if flight.last_action is not None else None,
            next_action=NextAction.from_result(flight.next_action),
            boards=[Board.from_model(board) for board in flight.boards.values()],
            current_board=current_board.job.name if current_board is not None else None,
            current_board_state=current_board.state if current_board is not None else None,
            current_placement=Placement.from_model(current_placement) if current_placement is not None else None,
            pause_points=list(flight.pause_points.pause_points),
            pause_on_fail=flight.pause_points.pause_on_fail,
            paused_on=PausedOn.from_model(flight.paused_on),
            total_placements=flight.total_placements,
            completed_placements=flight.completed_placements,
        )


class PausedOn(Schema, frozen=True):
    last_action: m.LastActionType
    board: str
    placement: str
    pause_point: m.PausePoint

    @classmethod
    def from_model(cls, paused_on: m.PausedOn | None):
        if paused_on is None:
            return None

        return cls(
            last_action=paused_on.last_action.type,
            board=paused_on.placement.board.job.name,
            placement=paused_on.placement.job.name,
            pause_point=paused_on.pause_point,
        )


class LastAction(Schema, frozen=True):
    type: m.LastActionType
    board: str | None
    placement: str | None
    description: str
    finished_ms: int

    @classmethod
    def from_model(cls, action: m.LastAction | None):
        if action is None:
            return None

        return cls(
            type=action.type,
            board=action.board,
            placement=action.placement,
            description=action.description,
            finished_ms=action.finished_ms,
        )


class NextAction(Schema, frozen=True):
    type: m.NextActionType
    board: str | None
    placement: str | None
    description: str
    failed_reason: m.FailedReason | None
    invalid_reason: str | None

    @classmethod
    def from_result(cls, action: m.NextAction):
        return cls(
            type=action.type,
            board=action.board,
            placement=action.placement,
            description=action.description,
            failed_reason=action.failed_reason,
            invalid_reason=action.invalid_reason,
        )


class Board(Schema, frozen=True):
    name: str
    state: m.BoardState
    outcome: m.BoardOutcome | None
    placements: Sequence[OverviewPlacement]
    timespan: Timespan | None
    is_done: bool
    is_skippable: bool
    is_cancellable: bool
    world_position: Vec2
    world_rotation: Angle

    @classmethod
    def from_model(cls, board: m.Board):
        return cls(
            name=board.job.name,
            state=board.state,
            outcome=board.outcome,
            placements=[OverviewPlacement.from_model(p) for p in board.placements.values()],
            timespan=Timespan.from_model(board.timespan),
            is_done=board.is_done,
            is_skippable=board.is_skippable,
            is_cancellable=board.is_cancellable,
            world_position=board.pose.world_position,
            world_rotation=board.pose.world_rotation,
        )


class OverviewPlacement(Schema, frozen=True):
    """This is a simplified version of Placement that only includes the fields necessary for the flight overview."""

    board_name: str
    name: str

    state: m.PlacementState
    outcome: m.PlacementOutcome | None
    failed_reason: m.FailedReason | None
    timespan: Timespan | None

    part_name: str
    nozzle: str
    feeder_name: str | None

    is_done: bool
    is_in_progress: bool
    is_skippable: bool
    is_cancellable: bool

    can_pause_after_feed: bool
    can_pause_after_pick: bool
    can_pause_after_align: bool

    @classmethod
    def from_model(cls, placement: m.Placement):
        return cls(
            board_name=placement.board_name,
            name=placement.name,
            state=placement.state,
            outcome=placement.outcome,
            failed_reason=placement.failed_reason,
            timespan=Timespan.from_model(placement.timespan),
            part_name=placement.part.name,
            nozzle=placement.part.nozzle,
            feeder_name=placement.feeder_name,
            is_done=placement.is_done,
            is_in_progress=placement.is_in_progress,
            is_skippable=placement.is_skippable,
            is_cancellable=placement.is_cancellable,
            can_pause_after_feed=placement.can_pause_after_feed,
            can_pause_after_pick=placement.can_pause_after_pick,
            can_pause_after_align=placement.can_pause_after_align,
        )


class Placement(Schema, frozen=True):
    board_name: str
    name: str

    part: job.rpc.Part

    state: m.PlacementState
    outcome: m.PlacementOutcome | None
    failed_reason: m.FailedReason | None
    timespan: Timespan | None

    takeover_state: m.TakeoverState | None
    takeover_reason: m.TakeoverState | None

    feed_count: int
    feeder_name: str | None
    feed_result: FeedResult | None
    feed_info: feeders.FeedInfo | None
    feed_timespan: Timespan | None

    pick_count: int
    pick_position: Vec3 | None = None
    pick_result: PickResult | None
    picked_part: PickedPart | None
    pick_timespan: Timespan | None

    destination_pose: PlacementPose
    target_part_pose: TargetPartPose | None = None
    machine_align_count: int
    machine_align_result: AlignResult | None
    align_result: AlignResult | None
    part_pose: PartPose | None
    adjusted_part_pose: PartPose | None
    detection_options: DetectionOptions
    adjusted_detection_options: DetectionOptions | None
    aligned_part: AlignedPart | None
    align_timespan: Timespan | None

    discard_count: int
    is_discardable: bool
    is_skippable: bool
    is_cancellable: bool

    @classmethod
    def from_model(cls, placement: m.Placement):
        return cls(
            board_name=placement.board_name,
            name=placement.name,
            part=job.rpc.Part.from_model(placement.part),
            state=placement.state,
            outcome=placement.outcome,
            failed_reason=placement.failed_reason,
            timespan=Timespan.from_model(placement.timespan),
            takeover_state=placement.takeover_state,
            takeover_reason=placement.takeover_reason,
            # Feeding
            feeder_name=placement.feeder_name,
            feed_result=map_either(
                placement.feed_result,
                lambda fr: fr,
                FeedError.from_model,
            ),
            feed_info=placement.feed_info,
            feed_count=placement.feed_count,
            feed_timespan=Timespan.from_model(placement.feed_timespan),
            # Picking
            pick_position=placement.pick_position,
            pick_result=map_either(
                placement.pick_result,
                PickedPart.from_model,
                PickError.from_model,
            ),
            picked_part=PickedPart.from_model(placement.picked_part) if placement.picked_part is not None else None,
            pick_count=placement.pick_count,
            pick_timespan=Timespan.from_model(placement.pick_timespan),
            # Aligning
            destination_pose=PlacementPose.from_model(placement.destination_pose),
            target_part_pose=TargetPartPose.from_model(placement.target_part_pose)
            if placement.target_part_pose is not None
            else None,
            machine_align_count=placement.machine_align_count,
            detection_options=DetectionOptions.from_model(placement.detection_options),
            part_pose=PartPose.from_model(placement.part_pose) if placement.part_pose is not None else None,
            adjusted_part_pose=PartPose.from_model(placement.adjusted_part_pose)
            if placement.adjusted_part_pose is not None
            else None,
            adjusted_detection_options=DetectionOptions.from_model(placement.adjusted_detection_options)
            if placement.adjusted_detection_options
            else None,
            machine_align_result=map_either(
                placement.machine_align_result,
                AlignedPart.from_model,
                AlignError.from_model,
            ),
            align_result=map_either(
                placement.align_result,
                AlignedPart.from_model,
                AlignError.from_model,
            ),
            aligned_part=AlignedPart.from_model(placement.aligned_part) if placement.aligned_part is not None else None,
            align_timespan=Timespan.from_model(placement.align_timespan),
            # Discarding
            discard_count=placement.discard_count,
            is_discardable=placement.is_discardable,
            # Finalization
            is_skippable=placement.is_skippable,
            is_cancellable=placement.is_cancellable,
        )


class DetectionOptions(Schema, frozen=True):
    light_sensitivity: float
    diameter: float

    @classmethod
    def from_model(cls, options: m.DetectionOptions):
        return cls(
            light_sensitivity=options.light_sensitivity,
            diameter=options.diameter,
        )

    def to_model(self) -> m.DetectionOptions:
        return m.DetectionOptions(
            light_sensitivity=self.light_sensitivity,
            size=Vec2(self.diameter, self.diameter),
        )


class FeedError(Schema, frozen=True):
    reason: m.FeedFailedReason
    message: str
    error: CapturedException | None = None

    @classmethod
    @cached_converter
    def from_model(cls, feed_error: m.FeedError):
        return cls(
            reason=feed_error.reason,
            message=feed_error.message,
            error=exception_to_schema(feed_error.error),
        )


type FeedResult = Result[feeders.FeedInfo, FeedError]


class PickedPart(Schema, frozen=True):
    by: m.PickedBy
    position: Vec3 | None

    @classmethod
    @cached_converter
    def from_model(cls, picked_part: m.PickedPart):
        return cls(
            by=picked_part.by,
            position=picked_part.position,
        )


class PickError(Schema, frozen=True):
    reason: m.PickFailedReason
    message: str
    error: CapturedException | None = None

    @classmethod
    @cached_converter
    def from_model(cls, pick_error: m.PickError):
        return cls(
            reason=pick_error.reason,
            message=pick_error.message,
            error=exception_to_schema(pick_error.error, stack_limit=5),
        )


type PickResult = Result[PickedPart, PickError]


def _image_url(image: ImageOrRef | None) -> str | None:
    match image:
        case ImageRef(url=url):
            return url
        case _:
            return None


class AlignError(Schema, frozen=True):
    by: m.AlignedBy
    message: str
    pose: PartPose | None = None
    error: CapturedException | None = None
    original_image_url: str | None = None
    annotated_image_url: str | None = None

    @classmethod
    @cached_converter
    def from_model(cls, align_error: m.AlignError):
        match align_error:
            case m.MachineAlignError():
                return cls(
                    by=align_error.by,
                    pose=PartPose.from_model(align_error.pose),
                    message=align_error.message,
                    error=exception_to_schema(align_error.error, stack_limit=5),
                    original_image_url=_image_url(align_error.original_image),
                    annotated_image_url=_image_url(align_error.annotated_image),
                )
            case m.OperatorAlignError():
                return cls(
                    by=align_error.by,
                    message=align_error.message,
                )


class PlacementPose(Schema, frozen=True):
    local_position: Vec2
    local_rotation: Angle
    world_position: Vec2
    world_rotation: Angle

    @classmethod
    @cached_converter
    def from_model(cls, pose: PNPPlacementPose):
        return cls(
            local_position=pose.local_position,
            local_rotation=pose.local_rotation,
            world_position=pose.world_position,
            world_rotation=pose.world_rotation,
        )


class TargetPartPose(Schema, frozen=True):
    nozzle: str
    thickness: float
    destination_rotation: Angle
    initial_rotation: Angle
    estimated_nozzle_rotation: Angle

    @classmethod
    @cached_converter
    def from_model(cls, target: m.TargetPartPose):
        return cls(
            nozzle=target.nozzle,
            thickness=target.part_thickness,
            destination_rotation=target.destination_rotation,
            initial_rotation=target.initial_rotation,
            estimated_nozzle_rotation=target.estimated_nozzle_rotation,
        )


class PartPose(Schema, frozen=True):
    target: TargetPartPose
    reference_position: Vec3
    head_position: Vec2
    nozzle_position: Vec3
    nozzle_rotation: Angle
    offset_from_reference: Vec3
    offset_from_head: Vec2

    @classmethod
    @cached_converter
    def from_model(cls, part_pose: m.PartPose):
        return cls(
            target=TargetPartPose.from_model(part_pose.target),
            reference_position=part_pose.reference_position,
            head_position=part_pose.head_position,
            nozzle_position=part_pose.nozzle_position,
            nozzle_rotation=part_pose.nozzle_rotation,
            offset_from_reference=part_pose.offset_from_reference,
            offset_from_head=part_pose.offset_from_head,
        )


class AlignedPart(Schema, frozen=True):
    by: m.AlignedBy
    pose: PartPose
    detection_options: DetectionOptions | None
    original_image_url: str | None = None
    annotated_image_url: str | None = None

    @classmethod
    @cached_converter
    def from_model(cls, aligned_part: m.AlignedPart):
        match aligned_part:
            case m.MachineAlignedPart():
                detection_options = aligned_part.detection_options
                original_image_url = _image_url(aligned_part.original_image)
                annotated_image_url = _image_url(aligned_part.annotated_image)
            case m.OperatorAlignedPart():
                detection_options = None
                original_image_url = None
                annotated_image_url = None

        return cls(
            by=aligned_part.by,
            pose=PartPose.from_model(aligned_part.pose),
            detection_options=DetectionOptions.from_model(detection_options) if detection_options is not None else None,
            original_image_url=original_image_url,
            annotated_image_url=annotated_image_url,
        )


type AlignResult = Result[AlignedPart, AlignError]


Placement.model_rebuild()
Flight.model_rebuild()
