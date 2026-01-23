# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

from loglady import CapturedException

from glimmer.common.geometry.angle import Angle
from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.result import Result, map_either
from glimmer.common.schema import Schema
from glimmer.dogfood.app import feeders
from glimmer.dogfood.app.flight import sequencer
from glimmer.dogfood.app.managed_images import ImageRef
from glimmer.dogfood.common import rpc

from . import models as m
from . import runner as r
from . import service as s
from .pause_points import FailurePoint, PauseableState, PausePoint
from .repository import Repository
from .service import Service


def setup(
    *,
    rpc: rpc.Registrar,
    repository: Repository,
    runner: r.Runner,
):
    rpc.register(
        controller=Controller(
            runner=runner,
        ),
    )

    def handle_changed(*args, **kwargs):
        rpc.notify(
            "flight",
            dict(flight=Flight.from_runner(runner)),
        )

    repository.add_listener(handle_changed)
    runner.on_advance.add_listener(handle_changed)
    runner.on_pause_point.add_listener(handle_changed)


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
        state: PauseableState | None = None,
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
        state: PauseableState | None = None,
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
    def advance(self) -> AdvanceResult:
        result = self.flight.advance()
        return AdvanceResult.from_result(result)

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


class Flight(Schema, frozen=True):
    # Runner state
    runner_state: r.State
    advance_result: AdvanceResult | None = None
    pause_point: PausePoint | FailurePoint | None
    pause_points: Sequence[PausePoint]

    # Flight model state
    state: m.State
    outcome: m.Outcome | None = None
    boards: Sequence[Board] = ()
    current_board: str | None = None
    current_placement: str | None = None
    next_action: SequencerResult | None = None

    @classmethod
    def from_runner(cls, runner: r.Runner):
        flight = runner.flight.get()
        return cls(
            runner_state=runner.state,
            advance_result=AdvanceResult.from_result(runner.advance_result)
            if runner.advance_result is not None
            else None,
            pause_point=runner.pause_point,
            pause_points=list(runner.pause_points.pause_points),
            state=flight.state,
            outcome=flight.outcome,
            boards=[Board.from_model(board) for board in flight.boards.values()],
            current_board=flight.current_board.job.name if flight.current_board is not None else None,
            current_placement=flight.current_placement.job.name if flight.current_placement is not None else None,
            next_action=SequencerResult.from_result(sequencer.next_action(flight)),
        )


class SequencerResult(Schema, frozen=True):
    description: str
    action: sequencer.Action
    board: str | None
    placement: str | None

    @classmethod
    def from_result(cls, result: sequencer.Result):
        return cls(
            description=result.description,
            action=result.action,
            board=result.board.job.name if result.board is not None else None,
            placement=result.placement.job.name if result.placement is not None else None,
        )


class Board(Schema, frozen=True):
    name: str
    state: m.BoardState
    outcome: m.BoardOutcome | None = None
    placements: Sequence[Placement]

    @classmethod
    def from_model(cls, board: m.Board):
        return cls(
            name=board.job.name,
            state=board.state,
            outcome=board.outcome,
            placements=[Placement.from_model(p) for p in board.placements.values()],
        )


class Placement(Schema, frozen=True):
    board_name: str
    name: str

    state: m.PlacementState
    outcome: m.PlacementOutcome | None = None
    failed_reason: m.FailedReason | None = None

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
            state=placement.state,
            outcome=placement.outcome,
            failed_reason=placement.failed_reason,
            feeder_name=placement.feeder_name,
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


def _image_url(image: m.ImageOrRef | None) -> str | None:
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


class AdvanceResult(Schema, frozen=True):
    status: s.AdvanceOutcome
    board: str | None
    placement: str | None

    @classmethod
    def from_result(cls, result: s.AdvanceResult):
        return cls(
            status=result.outcome,
            board=result.board.job.name if result.board is not None else None,
            placement=result.placement.job.name if result.placement is not None else None,
        )


Flight.model_rebuild()
