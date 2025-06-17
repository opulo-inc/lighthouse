# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import ClassVar, override

from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.dogfood.core import workflow
from glimmer.dogfood.core.activity import IActivity
from glimmer.dogfood.models import PartConfig, PhotonFeeders
from glimmer.dogfood.models.job import Board, Job, PlaceablePlacement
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
from glimmer.pnp.errors import DetectionError, PickAndPlaceError
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.vision.part_detection import PartDetector

from . import flight_workflow
from .activity_context import ActivityContext


@dataclass
class FlightActivity(IActivity):
    name: ClassVar[str] = "flight"
    context: ActivityContext

    _workflow_model: _WorkflowModel = field(init=False)
    _workflow_state: flight_workflow.State = field(init=False, default_factory=flight_workflow.State)
    _workflow: flight_workflow.Workflow = field(init=False)
    _workflow_runner: flight_workflow.Runner = field(init=False)

    def __post_init__(self):
        self._workflow_model = _WorkflowModel(state=self._workflow_state, context=self.context)
        self._workflow = flight_workflow.Workflow(model=self._workflow_model)
        self._workflow_runner = flight_workflow.Runner(self._workflow)

    @override
    def enter(self) -> None:
        self.context.initialize_feeders()
        self._step()

    @override
    def exit(self) -> None:
        self._workflow_runner.cancel()
        self.context.on_state_changed.fire()

    def _step(self) -> workflow.IAction | None:
        # Step through the workflow, running any action methods until we reach a progress report or the end of the
        # workflow. Stepping through this way lets us update the UI state before and after each action, which could be
        # long-running function.
        action = None
        for action in self._workflow_runner.continue_until_report_progress():
            self._workflow_model.state.action = action.name
            self.context.on_state_changed.fire()
        return action

    def advance(self) -> flight_workflow.Progress | None:
        self._step()
        return self._workflow_state.progress

    def get_progress(self) -> flight_workflow.Progress | None:
        return self._workflow_state.progress

    def cancel(self) -> None:
        self.context.activity_manager.change_activity("default")


@dataclass(kw_only=True)
class _WorkflowModel(flight_workflow.IModel):
    state: flight_workflow.State
    context: ActivityContext

    @property
    def job(self) -> Job:
        return self.context.job

    @property
    def feeders(self) -> PhotonFeeders:
        return self.context.feeders

    @property
    def pnp(self) -> PickAndPlace:
        return self.context.lumen.pnp

    @property
    def report(self) -> JobReport:
        return self.job.report

    current_board_name: str | None = field(default=None, init=False)
    current_placement_reference: str | None = field(default=None, init=False)
    last_feeder_name: str | None = field(default=None, init=False)

    @override
    def get_boards(self) -> dict[str, Board]:
        return self.job.enabled_boards

    @override
    def on_board_started(self, board: Board) -> None:
        self.current_board_name = board.name
        self.report.add(StartedBoard(board_name=board.name, board_pose=board.pose))

    @override
    def on_board_finished(self, board: Board) -> None:
        self.report.add(FinishedBoard(board_name=board.name))

    @override
    def on_placement_started(self, placement: PlaceablePlacement) -> None:
        self.current_board_name = placement.board_name
        self.current_placement_reference = placement.reference
        self.report.add(
            StartedPlacement(
                board_name=placement.board_name,
                placement_reference=placement.reference,
                placement_pose=placement.pose,
            )
        )

    @override
    def on_placement_finished(self, placement: PlaceablePlacement) -> None:
        self.current_placement_reference = None
        self.report.add(
            FinishedPlacement(
                board_name=placement.board_name,
                placement_reference=placement.reference,
            )
        )

    @workflow.action
    @override
    def park(self) -> None:
        self.pnp.move_xy(*self.pnp.settings.homing_fiducial_position, safe_z=True)

    @workflow.action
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

    @workflow.action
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

    @workflow.action
    @override
    def visual_align(self, nozzle: str, part_config: PartConfig, target_rotation: Angle) -> bool:
        detector = PartDetector(
            part_diameter_mm=part_config.diameter,
            light_sensitivity=part_config.light_sensitivity,
        )

        try:
            result = self.pnp.align_part(
                nozzle=nozzle,
                detector=detector,
                target_rotation=target_rotation,
            )
        except DetectionError as err:
            err.save_chart("failed.png")
            # TODO: This should be added to the report and to the job.
            self.context.log.error(msg="Failed to visually align part", nozzle=nozzle, part=part_config)
            return False
        except PickAndPlaceError:
            # TODO: This should be added to the report and to the job.
            self.context.log.error(msg="Failed to visually align part", nozzle=nozzle, part=part_config)
            return False

        self.report.add(
            VisuallyAlignedPart.create_from_result(
                board_name=self.current_board_name or "",
                placement_reference=self.current_placement_reference or "",
                nozzle=nozzle,
                result=result,
            )
        )

        self.context.set_vision_snapshot(result.annotated_image)

        return True

    @workflow.action
    @override
    def nonvisual_align(self, nozzle: str, target_rotation: Angle) -> bool:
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
        return True

    @workflow.action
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

    @workflow.action
    @override
    def discard(self, nozzle: str) -> None:
        self.pnp.discard_part(nozzle=nozzle)
        # TODO: Add to report
