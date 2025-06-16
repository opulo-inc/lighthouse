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
from glimmer.dogfood.models import BoardConfig, PartConfig, PlacementConfig
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.pnp.placement_pose import PlacementPose


@dataclass
class Workflow:
    model: IModel
    current_progress: Progress | None = field(default=None, init=False)

    async def run(self) -> None:
        # Work through the job one board at a time.
        board_configs = self.model.get_board_configs()

        for n, (board_name, board_config) in enumerate(board_configs.items(), 1):
            await self.model.report_progress(
                ProgressMessage.on_board, board_name=board_name, n=str(n), count=str(len(board_configs))
            )
            await self.run_board(board_config=board_config)

        # Finally, park the machine
        await self.model.report_progress(ProgressMessage.parking)
        await self.model.park()

        await self.model.report_progress(ProgressMessage.done)

    __call__ = run

    async def run_board(self, board_config: BoardConfig):
        board_pose = self.model.get_board_pose(board_config.name)
        placement_configs = board_config.placeable_placements()
        placement_poses = {k: v.local_pose() for k, v in placement_configs.items()}
        placement_poses = BoardPosedPlacements.create(board_pose=board_pose, placement_poses=placement_poses)

        self.model.on_board_started(board_name=board_config.name)

        for n, (reference, placement_config) in enumerate(placement_configs.items(), 1):
            await self.model.report_progress(
                ProgressMessage.on_placement,
                board_name=board_config.name,
                placement_reference=reference,
                n=str(n),
                count=str(len(placement_configs)),
            )
            placement_pose = placement_poses[reference]
            await self.run_placement(board_config.name, placement_config, placement_pose)

        self.model.on_board_finished(board_config.name)

    async def run_placement(self, board_name: str, placement: PlacementConfig, placement_pose: PlacementPose):
        part_name = placement.part
        assert part_name is not None
        part_config = self.model.get_part_config(part_name)
        nozzle = part_config.nozzle

        target_rotation = placement_pose.world_rotation
        target_position = placement_pose.world_position

        report_context = dict(
            board_name=board_name, placement_reference=placement.reference, part_name=part_name, nozzle=nozzle
        )

        self.model.on_placement_started(
            board_name=board_name, placement_reference=placement.reference, placement_pose=placement_pose
        )

        # Feed
        await self.model.report_progress(ProgressMessage.feeding_part, **report_context)
        pick_xyz = await self.model.feed_part(part_name)

        # Pick
        await self.model.report_progress(
            ProgressMessage.picking_part, **(report_context | dict(pick_xyz=f"{pick_xyz::sh}"))
        )
        await self.model.pick(nozzle, pick_xyz)

        # Align
        if part_config.use_visual_align:
            await self.model.report_progress(ProgressMessage.visually_aligning_part, **report_context)
            await self.model.visual_align(nozzle=nozzle, part_config=part_config, target_rotation=target_rotation)
        else:
            await self.model.report_progress(ProgressMessage.nonvisually_aligning_part, **report_context)
            await self.model.nonvisual_align(nozzle=nozzle, target_rotation=target_rotation)

        # Place
        await self.model.report_progress(ProgressMessage.placing_part, **report_context)
        await self.model.place(nozzle, target_position)

        self.model.on_placement_finished(board_name=board_name, placement_reference=placement.reference)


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

    def get_board_configs(self) -> dict[str, BoardConfig]: ...
    def get_board_pose(self, board_name: str) -> BoardPose: ...
    def get_part_config(self, part_name: str) -> PartConfig: ...

    async def park(self) -> None: ...
    async def feed_part(self, part_name: str) -> Vec3: ...
    async def pick(self, nozzle: str, xyz: Vec3) -> None: ...
    async def visual_align(self, nozzle: str, part_config: PartConfig, target_rotation: Angle) -> None: ...
    async def nonvisual_align(self, nozzle: str, target_rotation: Angle) -> None: ...
    async def place(self, nozzle: str, xy: Vec2) -> None: ...

    def on_board_started(self, board_name: str) -> None: ...
    def on_board_finished(self, board_name: str) -> None: ...
    def on_placement_started(
        self, board_name: str, placement_reference: str, placement_pose: PlacementPose
    ) -> None: ...
    def on_placement_finished(self, board_name: str, placement_reference: str) -> None: ...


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
