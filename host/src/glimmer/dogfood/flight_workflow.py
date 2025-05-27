# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Protocol

from glimmer.common.aio.suspend_resume import SuspendResumeHelper
from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.pnp.placement_pose import PlacementPose
from glimmer.pnp.pnp import PickAndPlace

from .job_config import BoardConfig, JobConfig, PartConfig, PlacementConfig


class IFlightWorkflowActions(Protocol):
    async def report_progress(self, message: str) -> None: ...

    def park(self) -> None: ...
    def feed_part(self, part_name: str) -> Vec3: ...
    def pick(self, nozzle: str, xyz: Vec3) -> None: ...
    def visual_align(self, nozzle: str, part_config: PartConfig, target_rotation: Angle) -> None: ...
    def nonvisual_align(self, nozzle: str, target_rotation: Angle) -> None: ...
    def place(self, nozzle: str, xy: Vec2) -> None: ...


@dataclass
class FlightWorkflow:
    actions: IFlightWorkflowActions

    config: JobConfig
    pnp: PickAndPlace
    board_poses: dict[str, BoardPose] = field(default_factory=dict)

    async def run(self):
        # Work through the job one board at a time.
        enabled_boards = self.config.enabled_boards()

        for n, (board_name, board_config) in enumerate(enabled_boards.items(), 1):
            board_pose = self.board_poses[board_name]

            await self.actions.report_progress(f"Working on board {board_name} {n}/{len(enabled_boards)}...")

            await self._run_board(board_config=board_config, board_pose=board_pose)

        # Finally, park the machine
        await self.actions.report_progress("Parking...")
        self.actions.park()
        await self.actions.report_progress("Done")

    async def _run_board(self, board_config: BoardConfig, board_pose: BoardPose):
        placement_configs = board_config.placeable_placements()
        placement_infos = {ref: p.info for ref, p in placement_configs.items()}
        placement_poses = BoardPosedPlacements(board_pose=board_pose, placements=placement_infos)

        for n, (reference, placement_config) in enumerate(placement_configs.items(), 1):
            await self.actions.report_progress(
                f"Working on placement {board_config.name}:{reference} {n}/{len(placement_configs)}..."
            )
            placement_pose = placement_poses[reference]
            await self._run_placement(placement_config, placement_pose)

    async def _run_placement(self, placement: PlacementConfig, placement_pose: PlacementPose):
        part_name = placement.part
        assert part_name is not None
        part_config = self.config.parts[part_name]
        nozzle = part_config.nozzle

        target_rotation = placement_pose.world_rotation()
        target_position = placement_pose.world_position()

        # Feed
        await self.actions.report_progress(f"Feeding part {part_name}...")
        pick_xyz = self.actions.feed_part(part_name)

        # Pick
        await self.actions.report_progress(f"Picking part {part_name} from {pick_xyz::sh} using {nozzle} nozzle...")
        self.actions.pick(nozzle, pick_xyz)

        # Align
        if part_config.use_visual_align:
            await self.actions.report_progress(f"Visually aligning {part_name} with {nozzle} nozzle...")
            self.actions.visual_align(nozzle=nozzle, part_config=part_config, target_rotation=target_rotation)
        else:
            await self.actions.report_progress(f"Aligning {part_name}...")
            self.actions.nonvisual_align(nozzle=nozzle, target_rotation=target_rotation)

        # Place
        await self.actions.report_progress(f"Placing {part_name} with {nozzle} nozzle...")
        self.actions.place(nozzle, target_position)


# TODO: Combine this with `PreflightWorkflowRunner`?
@dataclass
class FlightWorkflowRunner:
    suspend_resume: SuspendResumeHelper[str, None] = field(default_factory=SuspendResumeHelper[str, None])

    async def report_progress(self, message: str) -> None:
        return await self.suspend_resume.suspend(message)

    @property
    def current_progress(self) -> str | None:
        if self.is_complete() or self.was_cancelled():
            return None
        return self.suspend_resume.last_suspend_value(default=None)

    def start(self, workflow: FlightWorkflow) -> str | None:
        self.suspend_resume.create_task(workflow.run())
        return self.advance()

    def advance(self) -> str | None:
        if self.suspend_resume.is_suspended():
            self.suspend_resume.resume(None)
        return self.suspend_resume.run_until_suspend(default=None)

    def cancel(self):
        self.suspend_resume.cancel()

    def is_complete(self):
        task = self.suspend_resume.task
        return task is not None and task.done() and not task.cancelled() and not task.exception()

    def was_cancelled(self):
        return self.suspend_resume.task is not None and self.suspend_resume.task.cancelled()


def assert_progress(progress: str | None, match_message: str) -> None:
    assert progress is not None, "expected progress, got None"
    assert re.search(match_message, progress), f"progress {progress!r} did not match {match_message!r}"
