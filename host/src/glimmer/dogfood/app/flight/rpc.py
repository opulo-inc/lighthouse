# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from loglady import CapturedException

from glimmer.common.events import Event
from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.common.result import Result, map_either
from glimmer.common.schema import Schema
from glimmer.dogfood.app import feeders
from glimmer.dogfood.app.managed_images import ImageOrRef, ImageRef
from glimmer.dogfood.common import rpc

from . import models as m
from . import runner as r
from .service import Service


def setup(
    *,
    rpc: rpc.Registrar,
    runner: r.Runner,
    on_flight_saved: Event[m.Flight],
):
    rpc.register(
        controller=Controller(
            runner=runner,
        ),
    )

    def handle_saved_or_changed(*args, **kwargs):
        rpc.notify(
            "flight",
            [Flight.from_runner(runner)],
        )

    on_flight_saved(handle_saved_or_changed)
    runner.on_advance.add_listener(handle_saved_or_changed)
    runner.on_pause_point.add_listener(handle_saved_or_changed)


@rpc.controller(prefix="flight")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    runner: r.Runner

    @property
    def flight(self) -> Service:
        return self.runner.flight

    @rpc.method
    async def get(self) -> Flight:
        return Flight.from_runner(self.runner)

    # Autonomous operation

    @rpc.method
    def pause(self):
        self.runner.pause(wait=False)

    @rpc.method
    def resume(self):
        self.runner.resume()

    @rpc.method
    def add_pause_point(
        self,
        *,
        board: str | None = None,
        placement: str | None = None,
        part: str | None = None,
        state: m.PauseableState | None = None,
    ):
        self.runner.pause_points.add(
            board=board,
            placement=placement,
            part=part,
            state=state,
        )

    @rpc.method
    def remove_pause_point(
        self,
        *,
        board: str | None = None,
        placement: str | None = None,
        part: str | None = None,
        state: m.PauseableState | None = None,
    ):
        self.runner.pause_points.remove(
            board=board,
            placement=placement,
            part=part,
            state=state,
        )

    @rpc.method
    def set_pause_on_fail(self, *, enabled: bool):
        self.runner.pause_points.pause_on_fail = enabled

    # Step-by-step operation

    @rpc.method
    def advance(self) -> LastAction | None:
        flight = self.flight.advance()
        return LastAction.from_result(flight.last_action)

    @rpc.method
    def cancel(self) -> Flight:
        self.flight.cancel()
        return Flight.from_runner(self.runner)

    @rpc.method
    def cancel_current_board(self) -> Board:
        board = self.flight.cancel_current_board()
        return Board.from_model(board)

    @rpc.method
    def cancel_board(self, *, board_name: str) -> Board:
        board = self.flight.cancel_board(board_name=board_name)
        return Board.from_model(board)

    @rpc.method
    def cancel_current_placement(self) -> Placement | None:
        placement = self.flight.cancel_current_placement()
        return Placement.from_model(placement) if placement else None

    @rpc.method
    def cancel_placement(self, *, board_name: str, placement_name: str) -> Placement:
        placement = self.flight.cancel_placement(
            board_name=board_name,
            placement_name=placement_name,
        )
        return Placement.from_model(placement)

    # Operator-in-the-loop methods

    @rpc.method
    def feed(self) -> Placement:
        placement = self.flight.feed()
        return Placement.from_model(placement)

    @rpc.method
    def pick(self) -> Placement:
        placement = self.flight.pick()
        return Placement.from_model(placement)

    @rpc.method
    def mark_pick_failed(self) -> Placement:
        placement = self.flight.mark_pick_failed()
        return Placement.from_model(placement)

    @rpc.method
    def adjust_pick_position(self, *, position: Vec3) -> Placement:
        placement = self.flight.adjust_pick_position(position=position)
        return Placement.from_model(placement)

    @rpc.method
    def align(self) -> Placement:
        placement = self.flight.align()
        return Placement.from_model(placement)

    @rpc.method
    def adjust_detection_options(self, *, options: DetectionOptions) -> Placement:
        placement = self.flight.adjust_detection_options(options=options.to_model())
        return Placement.from_model(placement)

    @rpc.method
    def adjust_alignment(self, *, position: Vec2, rotation: Angle) -> Placement:
        placement = self.flight.adjust_alignment(
            position=position,
            rotation=rotation,
        )
        return Placement.from_model(placement)

    @rpc.method
    def confirm_aligned(self) -> Placement:
        placement = self.flight.confirm_aligned()
        return Placement.from_model(placement)

    # TODO: Place
    # TODO: Discard


class Flight(Schema, frozen=True):
    # Runner state
    runner_state: r.State
    pause_point: m.PausePoint | m.FailurePoint | None
    pause_points: Sequence[m.PausePoint]

    # Flight model state
    state: m.State
    outcome: m.Outcome | None = None
    boards: Sequence[Board] = ()
    current_board: str | None = None
    current_board_state: m.BoardState | None = None
    current_placement: str | None = None
    current_placement_state: m.PlacementState | None = None
    last_action: LastAction | None = None
    next_action: NextAction | None = None

    @classmethod
    def from_runner(cls, runner: r.Runner):
        flight = runner.flight.get()

        current_board = flight.current_board
        current_placement = flight.current_placement

        return cls(
            runner_state=runner.state,
            last_action=LastAction.from_result(flight.last_action) if flight.last_action is not None else None,
            pause_point=runner.pause_point,
            pause_points=list(runner.pause_points.pause_points),
            state=flight.state,
            outcome=flight.outcome,
            boards=[Board.from_model(board) for board in flight.boards.values()],
            current_board=current_board.job.name if current_board is not None else None,
            current_board_state=current_board.state if current_board is not None else None,
            current_placement=current_placement.job.name if current_placement is not None else None,
            current_placement_state=current_placement.state if current_placement is not None else None,
            next_action=NextAction.from_result(flight.next_action),
        )


class LastAction(Schema, frozen=True):
    type: m.LastActionType
    board: str | None
    placement: str | None
    description: str

    @classmethod
    def from_result(cls, result: m.LastAction | None):
        if result is None:
            return None

        return cls(
            type=result.type,
            board=result.board.job.name if result.board is not None else None,
            placement=result.placement.job.name if result.placement is not None else None,
            description=result.description,
        )


class NextAction(Schema, frozen=True):
    description: str
    action: m.NextActionType
    board: str | None
    placement: str | None

    @classmethod
    def from_result(cls, action: m.NextAction):
        return cls(
            description=action.description,
            action=action.type,
            board=action.board.job.name if action.board is not None else None,
            placement=action.placement.job.name if action.placement is not None else None,
        )


class Board(Schema, frozen=True):
    name: str
    state: m.BoardState
    outcome: m.BoardOutcome | None = None
    placements: Sequence[Placement]
    world_position: Vec2
    world_rotation: Angle

    @classmethod
    def from_model(cls, board: m.Board):
        return cls(
            name=board.job.name,
            state=board.state,
            outcome=board.outcome,
            placements=[Placement.from_model(p) for p in board.placements.values()],
            world_position=board.pose.world_position,
            world_rotation=board.pose.world_rotation,
        )


class Placement(Schema, frozen=True):
    board_name: str
    name: str
    part: str
    nozzle: str
    rotation_in_tape: Angle
    world_position: Vec2
    world_rotation: Angle

    state: m.PlacementState
    outcome: m.PlacementOutcome | None = None
    failed_reason: m.FailedReason | None = None

    feed_result: Result[feeders.FedPart, CapturedException] | None
    pick_position: Vec3 | None = None
    feeder_name: str | None
    fed_part: feeders.FedPart | None
    feed_count: int

    pick_result: PickResult | None
    pick_count: int

    detection_options: DetectionOptions
    aligned_part: AlignedPart | None
    align_result: AlignResult | None
    align_count: int

    discard_count: int = 0

    @classmethod
    def from_model(cls, placement: m.Placement):
        if placement.feed_result is None:
            feed_result = None
        else:
            feed_result = map_either(
                placement.feed_result,
                lambda fr: fr,
                lambda err: CapturedException.create(err, stack_limit=5),
            )

        if placement.pick_result is None:
            pick_result = None
        else:
            pick_result = map_either(
                placement.pick_result,
                lambda _: None,
                PickError.from_model,
            )

        if placement.align_result is None:
            align_result = None
        else:
            align_result = map_either(
                placement.align_result,
                AlignedPart.from_model,
                AlignError.from_model,
            )

        return cls(
            board_name=placement.job.board.name,
            name=placement.job.name,
            part=placement.part.name,
            nozzle=placement.part.nozzle,
            rotation_in_tape=placement.part.rotation_in_tape,
            world_position=placement.pose.world_position,
            world_rotation=placement.pose.world_rotation,
            state=placement.state,
            outcome=placement.outcome,
            failed_reason=placement.failed_reason,
            feeder_name=placement.feeder_name,
            feed_result=feed_result,
            fed_part=placement.fed_part,
            feed_count=placement.feed_count,
            pick_position=placement.pick_position,
            pick_result=pick_result,
            pick_count=placement.pick_count,
            detection_options=DetectionOptions.from_model(placement.detection_options),
            aligned_part=AlignedPart.from_model(placement.aligned_part) if placement.aligned_part is not None else None,
            align_result=align_result,
            align_count=placement.align_count,
            discard_count=placement.discard_count,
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


class PickError(Schema, frozen=True):
    reason: m.PickFailedReason
    message: str
    error: CapturedException | None = None

    @classmethod
    def from_model(cls, pick_error: m.PickError):
        return cls(
            reason=pick_error.reason,
            message=pick_error.message,
            error=CapturedException.create(pick_error.error, stack_limit=5),
        )


type PickResult = Result[None, PickError]


def _image_url(image: ImageOrRef | None) -> str | None:
    match image:
        case ImageRef(url=url):
            return url
        case _:
            return None


class AlignError(Schema, frozen=True):
    message: str
    error: CapturedException | None = None
    image_url: str | None = None

    @classmethod
    def from_model(cls, align_error: m.AlignError):
        return cls(
            message=align_error.message,
            error=CapturedException.create(align_error.error, stack_limit=5),
            image_url=_image_url(align_error.image),
        )


class AlignedPart(Schema, frozen=True):
    source: m.AlignedPartSource
    reference: Vec3
    position: Vec3
    offset: Vec3
    rotation: Angle
    detection_options: m.DetectionOptions | None
    image_url: str | None = None

    @classmethod
    def from_model(cls, aligned_part: m.AlignedPart):
        return cls(
            source=aligned_part.source,
            reference=aligned_part.reference,
            position=aligned_part.position,
            offset=aligned_part.offset,
            rotation=aligned_part.rotation,
            detection_options=aligned_part.detection_options,
            image_url=_image_url(aligned_part.image),
        )


type AlignResult = Result[AlignedPart, AlignError]


Placement.model_rebuild()
Flight.model_rebuild()
