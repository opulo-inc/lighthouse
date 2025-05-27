# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from types import EllipsisType
from typing import Protocol

from glimmer.common.aio.suspend_resume import SuspendResumeHelper
from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.pnp.placement_pose import PlacementPose
from glimmer.pnp.pnp import PickAndPlace

from .job_config import BoardConfig, JobConfig, PartConfig, PlacementConfig


@dataclass
class FlightWorkflow:
    actions: IActions

    config: JobConfig
    pnp: PickAndPlace
    board_poses: dict[str, BoardPose] = field(default_factory=dict)
    _report_progress_fn: _ReportProgressFn | None = field(init=False, default=None)

    async def _report_progress(self, message: ProgressMessage, **context: str) -> None:
        if self._report_progress_fn is None:
            return None
        return await self._report_progress_fn(ProgressReport(message, context=context))

    async def run(self, report_progress_fn: _ReportProgressFn) -> None:
        self._report_progress_fn = report_progress_fn

        # Work through the job one board at a time.
        enabled_boards = self.config.enabled_boards()

        for n, (board_name, board_config) in enumerate(enabled_boards.items(), 1):
            board_pose = self.board_poses[board_name]

            await self._report_progress(
                ProgressMessage.on_board, board_name=board_name, n=str(n), count=str(len(enabled_boards))
            )

            await self._run_board(board_config=board_config, board_pose=board_pose)

        # Finally, park the machine
        await self._report_progress(ProgressMessage.parking)
        self.actions.park()

        await self._report_progress(ProgressMessage.done)

    async def _run_board(self, board_config: BoardConfig, board_pose: BoardPose):
        placement_configs = board_config.placeable_placements()
        placement_infos = {ref: p.info for ref, p in placement_configs.items()}
        placement_poses = BoardPosedPlacements(board_pose=board_pose, placements=placement_infos)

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

    async def _run_placement(self, board_name: str, placement: PlacementConfig, placement_pose: PlacementPose):
        part_name = placement.part
        assert part_name is not None
        part_config = self.config.parts[part_name]
        nozzle = part_config.nozzle

        target_rotation = placement_pose.world_rotation()
        target_position = placement_pose.world_position()

        report_context = dict(
            board_name=board_name, placement_reference=placement.reference, part_name=part_name, nozzle=nozzle
        )

        # Feed
        await self._report_progress(ProgressMessage.feeding_part, **report_context)
        pick_xyz = self.actions.feed_part(part_name)

        # Pick
        await self._report_progress(ProgressMessage.picking_part, **(report_context | dict(pick_xyz=f"{pick_xyz::sh}")))
        self.actions.pick(nozzle, pick_xyz)

        # Align
        if part_config.use_visual_align:
            await self._report_progress(ProgressMessage.visually_aligning_part, **report_context)
            self.actions.visual_align(nozzle=nozzle, part_config=part_config, target_rotation=target_rotation)
        else:
            await self._report_progress(ProgressMessage.nonvisually_aligning_part, **report_context)
            self.actions.nonvisual_align(nozzle=nozzle, target_rotation=target_rotation)

        # Place
        await self._report_progress(ProgressMessage.placing_part, **report_context)
        self.actions.place(nozzle, target_position)


class IActions(Protocol):
    def park(self) -> None: ...
    def feed_part(self, part_name: str) -> Vec3: ...
    def pick(self, nozzle: str, xyz: Vec3) -> None: ...
    def visual_align(self, nozzle: str, part_config: PartConfig, target_rotation: Angle) -> None: ...
    def nonvisual_align(self, nozzle: str, target_rotation: Angle) -> None: ...
    def place(self, nozzle: str, xy: Vec2) -> None: ...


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


class _ReportProgressFn(Protocol):
    async def __call__(self, progress_report: ProgressReport) -> None: ...


# TODO: Combine this with `PreflightWorkflowRunner`?
@dataclass
class FlightWorkflowRunner:
    suspend_resume: SuspendResumeHelper[ProgressReport, None] = field(
        default_factory=SuspendResumeHelper[ProgressReport, None]
    )

    @property
    def current_progress(self) -> ProgressReport | None:
        if self.is_complete() or self.is_cancelled():
            return None
        return self.suspend_resume.last_suspend_value(default=None)

    def start(self, workflow: FlightWorkflow) -> ProgressReport | None:
        self.suspend_resume.create_task(workflow.run(self._report_progress_fn))
        return self.advance()

    async def _report_progress_fn(self, progress_report: ProgressReport) -> None:
        return await self.suspend_resume.suspend(progress_report)

    def advance(self) -> ProgressReport | None:
        if self.is_done():
            return None
        if self.suspend_resume.is_suspended():
            self.suspend_resume.resume(None)
        return self.suspend_resume.run_until_suspend(default=None)

    def cancel(self):
        self.suspend_resume.cancel()

    def is_done(self):
        return self.suspend_resume.is_done()

    def is_complete(self):
        return self.suspend_resume.is_complete()

    def is_cancelled(self):
        return self.suspend_resume.is_cancelled()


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
