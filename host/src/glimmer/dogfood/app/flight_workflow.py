# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Generator
from dataclasses import dataclass, field
from types import EllipsisType
from typing import Any, Protocol, override

from glimmer.common.events import Emitter, Event
from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.dogfood.core import workflow
from glimmer.dogfood.models import PartConfig
from glimmer.dogfood.models.job import Board, PlaceablePlacement


@dataclass
class Workflow:
    model: IModel
    current_progress: Progress | None = field(default=None, init=False)

    async def run(self) -> None:
        # Work through the job one board at a time.
        boards = self.model.get_boards()

        for n, board in enumerate(boards.values(), 1):
            await self.model.report_progress(
                ProgressMessage.on_board,
                board_name=board.name,
                n=str(n),
                count=str(len(boards)),
            )
            await self.run_board(board)

        # Finally, park the machine
        await self.model.report_progress(ProgressMessage.parking)
        await self.model.park()

        await self.model.report_progress(ProgressMessage.done)

    __call__ = run

    async def run_board(self, board: Board):
        placements = board.placeable_placements

        self.model.on_board_started(board)

        for n, (reference, placement) in enumerate(placements.items(), 1):
            await self.model.report_progress(
                ProgressMessage.on_placement,
                board_name=board.name,
                placement_reference=reference,
                n=str(n),
                count=str(len(placements)),
            )

            await self.run_placement(placement)

        self.model.on_board_finished(board)

    async def run_placement(self, placement: PlaceablePlacement):
        report_context = dict(
            board_name=placement.board_name,
            placement_reference=placement.reference,
            part_name=placement.part.name,
            nozzle=placement.part.nozzle,
        )

        self.model.on_placement_started(placement)

        await self.feed_and_pick(placement.part, report_context)

        continue_placement = await self.align(placement, report_context)

        if continue_placement:
            await self.place(placement, report_context)
        else:
            # TODO: Have a callback for on_align_failed
            await self.discard(placement)

        self.model.on_placement_finished(placement)

    async def feed_and_pick(self, part: PartConfig, report_context: dict[str, str]):
        await self.model.report_progress(ProgressMessage.feeding_part, **report_context)

        pick_xyz = await self.model.feed_part(part.name)

        await self.model.report_progress(
            ProgressMessage.picking_part, **(report_context | dict(pick_xyz=f"{pick_xyz::sh}"))
        )

        await self.model.pick(part.nozzle, pick_xyz)

    async def align(self, placement: PlaceablePlacement, report_context: dict[str, str]) -> bool:
        part = placement.part
        nozzle = part.nozzle
        target_rotation = placement.pose.world_rotation

        if placement.part.use_visual_align:
            await self.model.report_progress(ProgressMessage.visually_aligning_part, **report_context)
            return await self.model.visual_align(nozzle=nozzle, part_config=part, target_rotation=target_rotation)

        await self.model.report_progress(ProgressMessage.nonvisually_aligning_part, **report_context)
        return await self.model.nonvisual_align(nozzle=nozzle, target_rotation=target_rotation)

    async def place(self, placement: PlaceablePlacement, report_context: dict[str, str]):
        nozzle = placement.part.nozzle
        target_position = placement.pose.world_position

        await self.model.report_progress(ProgressMessage.placing_part, **report_context)
        await self.model.place(nozzle, target_position)

    async def discard(self, placement: PlaceablePlacement):
        await self.model.discard(placement.part.nozzle)


@dataclass
class Runner(workflow.Runner[Workflow, workflow.IEvent, workflow.HandlerAction]):
    def continue_until_report_progress(self) -> Generator[workflow.HandlerAction]:
        yield from self.continue_until(lambda a: workflow.ishandleraction(a, name="report_progress:suspend"))


class IModel(Protocol):
    state: State

    @workflow.action
    def report_progress(self, message: ProgressMessage, **context: str):
        self.state.progress = Progress(message=message, context=context)
        yield

    def get_boards(self) -> dict[str, Board]: ...

    async def park(self) -> None: ...
    async def feed_part(self, part_name: str) -> Vec3: ...
    async def pick(self, nozzle: str, xyz: Vec3) -> None: ...
    async def visual_align(self, nozzle: str, part_config: PartConfig, target_rotation: Angle) -> bool: ...
    async def nonvisual_align(self, nozzle: str, target_rotation: Angle) -> bool: ...
    async def place(self, nozzle: str, xy: Vec2) -> None: ...
    async def discard(self, nozzle: str) -> None: ...

    def on_board_started(self, board: Board) -> None: ...
    def on_board_finished(self, board: Board) -> None: ...
    def on_placement_started(self, placement: PlaceablePlacement) -> None: ...
    def on_placement_finished(self, placement: PlaceablePlacement) -> None: ...


@dataclass(kw_only=True)
class State:
    action: str | None = None
    progress: Progress = field(default_factory=lambda: Progress(), init=False)
    complete: bool = False

    on_changed: Event[State] = field(init=False, repr=False)
    _on_changed: Emitter = field(repr=False, default_factory=Emitter)

    def __post_init__(self):
        self.on_changed = self._on_changed.event

    @override
    def __setattr__(self, name: str, value: Any) -> None:
        super().__setattr__(name, value)
        if hasattr(self, "_on_changed"):
            self._on_changed.fire(self)


@dataclass(frozen=True)
class Progress:
    message: ProgressMessage = field(default_factory=lambda: ProgressMessage.not_started)
    context: dict[str, str] | None = field(default=None)


class ProgressMessage(enum.StrEnum):
    not_started = enum.auto()
    on_board = enum.auto()
    on_placement = enum.auto()
    parking = enum.auto()
    done = enum.auto()
    feeding_part = enum.auto()
    picking_part = enum.auto()
    visually_aligning_part = enum.auto()
    nonvisually_aligning_part = enum.auto()
    placing_part = enum.auto()


def assert_progress(
    progress: Progress | None,
    match_message: str,
    match_context: dict[str, str | EllipsisType] | None = None,
) -> None:
    __tracebackhide__ = True

    assert progress is not None, "expected progress, got None"
    message, context = progress.message, progress.context

    assert message == match_message, f"prompt message {message} did not match {match_message}"

    if match_context is not None:
        options_context_common = f"expected context to be {match_context!r}, got {context!r}"
        context = context or {}

        for key, value in match_context.items():
            assert key in context, f"{options_context_common}, missing key {key!r}"
            if value is not ...:
                assert context[key] == value, (
                    f"{options_context_common}, key {key!r} had value {context[key]!r}, expected {value!r}"
                )
