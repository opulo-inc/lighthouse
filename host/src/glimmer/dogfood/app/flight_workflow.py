# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from types import EllipsisType
from typing import Protocol

from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.dogfood.core.workflow import WorkflowRunner, suspend
from glimmer.dogfood.models import BoardConfig, PartConfig, PlacementConfig
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.pnp.placement_pose import PlacementPose


@dataclass
class FlightWorkflow:
    component: IComponent
    current_progress: ProgressReport | None = field(default=None, init=False)

    async def run(self) -> None:
        # Work through the job one board at a time.
        board_configs = self.component.get_board_configs()

        for n, (board_name, board_config) in enumerate(board_configs.items(), 1):
            await self._report_progress(
                ProgressMessage.on_board, board_name=board_name, n=str(n), count=str(len(board_configs))
            )
            await self._run_board(board_config=board_config)

        # Finally, park the machine
        await self._report_progress(ProgressMessage.parking)
        self.component.park()

        await self._report_progress(ProgressMessage.done)

    async def _run_board(self, board_config: BoardConfig):
        board_pose = self.component.get_board_pose(board_config.name)
        placement_configs = board_config.placeable_placements()
        placement_poses = {k: v.pose() for k, v in placement_configs.items()}
        placement_poses = BoardPosedPlacements.create(board_pose=board_pose, placement_poses=placement_poses)

        self.component.on_board_started(board_name=board_config.name)

        for n, (reference, placement_config) in enumerate(placement_configs.items(), 1):
            await self._report_progress(
                ProgressMessage.on_placement,
                board_name=board_config.name,
                placement_reference=reference,
                n=str(n),
                count=str(len(placement_configs)),
            )
            placement_pose = placement_poses[reference]
            await self._run_placement(board_config.name, placement_config, placement_pose)

        self.component.on_board_finished(board_config.name)

    async def _run_placement(self, board_name: str, placement: PlacementConfig, placement_pose: PlacementPose):
        part_name = placement.part
        assert part_name is not None
        part_config = self.component.get_part_config(part_name)
        nozzle = part_config.nozzle

        target_rotation = placement_pose.world_rotation
        target_position = placement_pose.world_position

        report_context = dict(
            board_name=board_name, placement_reference=placement.reference, part_name=part_name, nozzle=nozzle
        )

        self.component.on_placement_started(
            board_name=board_name, placement_reference=placement.reference, placement_pose=placement_pose
        )

        # Feed
        await self._report_progress(ProgressMessage.feeding_part, **report_context)
        pick_xyz = self.component.feed_part(part_name)

        # Pick
        await self._report_progress(ProgressMessage.picking_part, **(report_context | dict(pick_xyz=f"{pick_xyz::sh}")))
        self.component.pick(nozzle, pick_xyz)

        # Align
        if part_config.use_visual_align:
            await self._report_progress(ProgressMessage.visually_aligning_part, **report_context)
            self.component.visual_align(nozzle=nozzle, part_config=part_config, target_rotation=target_rotation)
        else:
            await self._report_progress(ProgressMessage.nonvisually_aligning_part, **report_context)
            self.component.nonvisual_align(nozzle=nozzle, target_rotation=target_rotation)

        # Place
        await self._report_progress(ProgressMessage.placing_part, **report_context)
        self.component.place(nozzle, target_position)

        self.component.on_placement_finished(board_name=board_name, placement_reference=placement.reference)

    async def _report_progress(self, message: ProgressMessage, **context: str) -> None:
        self.current_progress = ProgressReport(message, context=context)
        await suspend()


class IComponent(Protocol):
    def get_board_configs(self) -> dict[str, BoardConfig]: ...
    def get_board_pose(self, board_name: str) -> BoardPose: ...
    def get_part_config(self, part_name: str) -> PartConfig: ...

    def park(self) -> None: ...
    def feed_part(self, part_name: str) -> Vec3: ...
    def pick(self, nozzle: str, xyz: Vec3) -> None: ...
    def visual_align(self, nozzle: str, part_config: PartConfig, target_rotation: Angle) -> None: ...
    def nonvisual_align(self, nozzle: str, target_rotation: Angle) -> None: ...
    def place(self, nozzle: str, xy: Vec2) -> None: ...

    def on_board_started(self, board_name: str) -> None: ...
    def on_board_finished(self, board_name: str) -> None: ...
    def on_placement_started(
        self, board_name: str, placement_reference: str, placement_pose: PlacementPose
    ) -> None: ...
    def on_placement_finished(self, board_name: str, placement_reference: str) -> None: ...


class ProgressMessage(enum.StrEnum):
    on_board = enum.auto()
    on_placement = enum.auto()
    parking = enum.auto()
    done = enum.auto()
    feeding_part = enum.auto()
    picking_part = enum.auto()
    visually_aligning_part = enum.auto()
    nonvisually_aligning_part = enum.auto()
    placing_part = enum.auto()


@dataclass
class ProgressReport:
    message: ProgressMessage
    context: dict[str, str] | None = field(default=None)


@dataclass
class FlightWorkflowRunner(WorkflowRunner[FlightWorkflow]):
    @property
    def current_progress(self) -> ProgressReport | None:
        return self.workflow.current_progress


def assert_progress(
    progress: ProgressReport | None,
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
