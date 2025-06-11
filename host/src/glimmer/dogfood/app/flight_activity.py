# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar, override

from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.dogfood.core.activity import IActivity
from glimmer.dogfood.models import BoardConfig, FeedersConfig, JobConfig, PartConfig, PhotonFeeders
from glimmer.dogfood.models.job_report import (
    FedPart,
    FinishedBoard,
    FinishedPlacement,
    JobReport,
    NonvisuallyAlignedPart,
    PickedPart,
    PlacedPart,
    StartedBoard,
    StartedPlacement,
    VisuallyAlignedPart,
)
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.placement_pose import PlacementPose
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.vision.part_detection import PartDetector

from .activity_context import ActivityContext
from .flight_workflow import FlightWorkflow, FlightWorkflowRunner, IComponent, ProgressReport


@dataclass
class FlightActivity(IActivity):
    name: ClassVar[str] = "flight"
    context: ActivityContext

    _workflow: FlightWorkflow = field(init=False)
    _runner: FlightWorkflowRunner = field(init=False)
    _actions: _Actions = field(init=False)

    def __post_init__(self):
        self._actions = _Actions(context=self.context)
        self._workflow = FlightWorkflow(component=self._actions)
        self._runner = FlightWorkflowRunner(self._workflow)

    @override
    def enter(self) -> None:
        self.context.initialize_feeders()
        self._runner.advance()
        self.context.on_state_changed.fire()

    @override
    def exit(self) -> None:
        self._runner.cancel()

    def advance(self) -> ProgressReport | None:
        self._runner.advance()
        self.context.on_state_changed.fire()
        return self._runner.current_progress

    def get_progress(self) -> ProgressReport | None:
        return self._runner.current_progress

    def cancel(self) -> None:
        self.context.activity_manager.change_activity("default")


@dataclass(kw_only=True)
class _Actions(IComponent):
    context: ActivityContext

    @property
    def job_config(self) -> JobConfig:
        return self.context.config.job

    @property
    def feeders_config(self) -> FeedersConfig:
        return self.context.config.feeders

    @property
    def feeders(self) -> PhotonFeeders:
        return self.context.feeders

    @property
    def pnp(self) -> PickAndPlace:
        return self.context.lumen.pnp

    @property
    def report(self) -> JobReport:
        return self.context.job_report

    current_board_name: str | None = field(default=None, init=False)
    current_placement_reference: str | None = field(default=None, init=False)
    last_feeder_name: str | None = field(default=None, init=False)

    @override
    def get_board_configs(self) -> dict[str, BoardConfig]:
        return self.job_config.enabled_boards()

    @override
    def get_board_pose(self, board_name: str) -> BoardPose:
        if board_pose := self.context.board_poses.get(board_name):
            return board_pose
        # If the board pose is not measured, use the rough pose.
        return self.job_config.boards[board_name].rough_pose()

    @override
    def get_part_config(self, part_name: str) -> PartConfig:
        return self.job_config.parts[part_name]

    @override
    def on_board_started(self, board_name: str) -> None:
        self.current_board_name = board_name
        self.report.add(StartedBoard(board_name=board_name, board_pose=self.get_board_pose(board_name)))

    @override
    def on_board_finished(self, board_name: str) -> None:
        self.report.add(FinishedBoard(board_name=board_name))

    @override
    def on_placement_started(self, board_name: str, placement_reference: str, placement_pose: PlacementPose) -> None:
        self.current_board_name = board_name
        self.current_placement_reference = placement_reference
        self.report.add(
            StartedPlacement(
                board_name=board_name, placement_reference=placement_reference, placement_pose=placement_pose
            )
        )

    @override
    def on_placement_finished(self, board_name: str, placement_reference: str) -> None:
        self.current_placement_reference = None
        self.report.add(FinishedPlacement(board_name=board_name, placement_reference=placement_reference))

    @override
    def park(self) -> None:
        self.pnp.move_xy(*self.pnp.settings.homing_fiducial_position, safe_z=True)

    @override
    def feed_part(self, part_name: str) -> Vec3:
        result = self.feeders.feed_part(part_name)
        self.report.add(
            FedPart(
                board_name=self.current_board_name or "",
                placement_reference=self.current_placement_reference or "",
                feeder_name=result.feeder_name,
                pick_xyz=result.pick_xyz,
            )
        )
        self.last_feeder_name = result.feeder_name
        return result.pick_xyz

    @override
    def pick(self, nozzle: str, xyz: Vec3) -> None:
        self.pnp.pick_part(nozzle=nozzle, x=xyz.x, y=xyz.y, z=xyz.z)
        self.report.add(
            PickedPart(
                board_name=self.current_board_name or "",
                placement_reference=self.current_placement_reference or "",
                nozzle=nozzle,
                feeder_name=self.last_feeder_name or "",
                pick_xyz=xyz,
            )
        )

    @override
    def visual_align(self, nozzle: str, part_config: PartConfig, target_rotation: Angle) -> None:
        detector = PartDetector(
            part_diameter_mm=part_config.diameter(),
            light_sensitivity=part_config.light_sensitivity,
        )

        # TODO: Check result/errors
        result = self.pnp.align_part(
            nozzle=nozzle,
            detector=detector,
            target_rotation=target_rotation,
        )
        self.report.add(
            VisuallyAlignedPart.create_from_result(
                board_name=self.current_board_name or "",
                placement_reference=self.current_placement_reference or "",
                nozzle=nozzle,
                result=result,
            )
        )

    @override
    def nonvisual_align(self, nozzle: str, target_rotation: Angle) -> None:
        self.pnp.rotate_nozzle(nozzle=nozzle, rotation=target_rotation)
        self.pnp.capture_unaligned_part_pose(nozzle=nozzle)
        self.report.add(
            NonvisuallyAlignedPart(
                board_name=self.current_board_name or "",
                placement_reference=self.current_placement_reference or "",
                nozzle=nozzle,
                target_rotation=target_rotation,
                nozzle_position=self.pnp.nozzle_position(nozzle).xy,
                nozzle_rotation=self.pnp.nozzle_rotation("left"),
            )
        )

    @override
    def place(self, nozzle: str, xy: Vec2) -> None:
        # TODO: Use part height?
        xyz = Vec3(xy.x, xy.y, self.pnp.settings.workplane_z)
        self.pnp.place_posed_part(
            nozzle=nozzle,
            x=xyz.x,
            y=xyz.y,
            z=xyz.z,
        )
        self.report.add(
            PlacedPart(
                board_name=self.current_board_name or "",
                placement_reference=self.current_placement_reference or "",
                nozzle=nozzle,
                place_xyz=xyz,
            )
        )
