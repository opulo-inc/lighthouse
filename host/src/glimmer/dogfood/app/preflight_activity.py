# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import ClassVar, override

from glimmer.common import itertools_ext
from glimmer.common.canvas2d import SupportsToImage
from glimmer.common.geometry import Vec2Like, Vec3, Vec3Like
from glimmer.dogfood.core import workflow
from glimmer.dogfood.core.activity import IActivity
from glimmer.dogfood.models import FeedersConfig, JobConfig, PhotonFeeders
from glimmer.dogfood.models.job_report import (
    CalibratedNozzleOffset,
    JobReport,
    MeasuredBoardPose,
    MeasuredFiducial,
    MechanicallyHomed,
    SetFeederPickXYZ,
    VisuallyHomed,
)
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.errors import DetectionError, PickAndPlaceError
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.vision.fiducial_detection import FiducialDetector

from . import preflight_workflow
from .activity_context import ActivityContext


@dataclass
class PreflightUIState:
    action: str | None = None
    prompt: preflight_workflow.Prompt | None = None
    mechanical_home_checked: bool = False
    visual_home_checked: bool = False
    nozzle_offsets_checked: bool = False
    feeders_checked: bool = False
    boards_checked: bool = False
    complete: bool = False


@dataclass
class PreflightActivity(IActivity):
    name: ClassVar[str] = "preflight"
    context: ActivityContext

    _workflow_model: _WorkflowModel = field(init=False)
    _workflow_state: preflight_workflow.State = field(init=False, default_factory=preflight_workflow.State)
    _workflow: preflight_workflow.Workflow = field(init=False)
    _workflow_runner: preflight_workflow.Runner = field(init=False)

    def __post_init__(self):
        self._workflow_model = _WorkflowModel(state=self._workflow_state, context=self.context)
        self._workflow = preflight_workflow.Workflow(model=self._workflow_model)
        self._workflow_runner = preflight_workflow.Runner(self._workflow)

    @override
    def enter(self) -> None:
        self._workflow_state.on_changed(lambda state: self.context.on_state_changed.fire())
        self._step()

    @override
    def exit(self) -> None:
        self._workflow_runner.cancel()
        self.context.on_state_changed.fire()

    def get_ui_state(self) -> PreflightUIState:
        state = self._workflow_model.state
        last_action = self._workflow_runner.last_action

        return PreflightUIState(
            action=last_action.name if last_action else None,
            prompt=state.prompt,
            mechanical_home_checked=state.mechanical_home_checked,
            visual_home_checked=state.visual_home_checked,
            nozzle_offsets_checked=state.nozzle_offsets_checked,
            feeders_checked=state.feeders_checked,
            boards_checked=state.boards_checked,
            complete=state.complete,
        )

    def _step(self) -> workflow.IAction | None:
        # Step through the workflow, running any action methods until we reach a prompt or the end of the workflow.
        # Stepping through this way lets us update the UI state before and after each action, which could be
        # long-running function.
        action = None
        for action in self._workflow_runner.continue_until_prompt():
            self._workflow_model.state.action = action.name

        return action

    def get_prompt(self) -> preflight_workflow.Prompt | None:
        return self._workflow_state.prompt

    def answer_prompt(self, response: str) -> preflight_workflow.Prompt | None:
        self._workflow_model.answer_prompt(response)
        self._step()

    def cancel(self) -> None:
        self.context.activity_manager.change_activity("default")

    def get_visual_home_image(self) -> str | None:
        if (image := self._workflow_model.visual_home_image) is None:
            return None
        return image.to_image().to_data_url("image/png")

    def get_nozzle_offset_calibration_image(self) -> str | None:
        if (image := self._workflow_model.nozzle_offset_calibration_image) is None:
            return None
        return image.to_image().to_data_url("image/png")

    def get_fiducial_image(self) -> SupportsToImage | None:
        return self._workflow_model.fiducial_calibration_image

    def jog_head(self, d_xy: Vec2Like):
        self.context.lumen.pnp.move_xy_relative(*d_xy, safe_z=True)

    def jog_nozzle(self, nozzle: str, d_xyz: Vec3Like):
        d_xyz = Vec3(d_xyz)
        self.context.lumen.pnp.move_nozzle_xy_relative(nozzle, *d_xyz.xy, safe_z=True)
        self.context.lumen.pnp.move_nozzle_z_relative(nozzle, d_xyz.z)

    def jog_feeder(self, feeder_name: str, dd: float): ...

    def start_flight(self) -> None:
        # TODO: Check that preflight is complete before starting flight.
        self.context.activity_manager.change_activity("flight")


@dataclass(kw_only=True)
class _WorkflowModel(preflight_workflow.IModel):
    state: preflight_workflow.State
    context: ActivityContext

    visual_home_image: SupportsToImage | None = field(init=False, default=None)
    nozzle_offset_calibration_image: SupportsToImage | None = field(init=False, default=None)
    fiducial_calibration_image: SupportsToImage | None = field(init=False, default=None)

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

    @override
    def get_boards_and_fiducials_to_check(self) -> Mapping[str, Sequence[str]]:
        return self.context.get_boards_and_fiducials_to_check()

    @override
    def get_feeders_to_check(self) -> Sequence[str]:
        return [feeder.name for feeder in self.feeders.enabled_feeders()]

    @override
    def must_check_feeders(self) -> bool:
        return any(self.feeders.enabled_but_not_ready_feeders())

    @override
    def must_mechanical_home(self) -> bool:
        return not self.pnp.is_homed()

    @override
    def must_visual_home(self) -> bool:
        return not self.pnp.is_xy_calibrated()

    @workflow.action
    @override
    def mechanical_home(self):
        self.pnp.home()
        self.report.add(MechanicallyHomed())

    @workflow.action
    @override
    def visual_home(self) -> bool:
        try:
            result = self.pnp.calibrate_xy()
        except (PickAndPlaceError, DetectionError):
            return False

        self.visual_home_image = result.annotated_image
        self.report.add(VisuallyHomed.create_from_result(result))

        return True

    @workflow.action
    @override
    def calibrate_nozzle_offset(self, nozzle: str):
        result = self.pnp.calibrate_nozzle_offset(nozzle)
        self.nozzle_offset_calibration_image = result.annotated_image
        self.report.add(CalibratedNozzleOffset.create_from_result(result=result, nozzle=nozzle))

    @workflow.action
    @override
    def measure_board_fiducial(self, board_name: str, fiducial_reference: str) -> None:
        rough_pose = self.job_config.boards[board_name].fiducial_rough_pose(fiducial_reference)
        board_position = rough_pose.local_position

        # TODO: Allow using the head position instead of the rough fiducial position
        rough_position = rough_pose.world_position

        # TODO: pull diameter, light sensitivity, and iterations from configuration
        detector = FiducialDetector(diameter_mm=1.1, light_sensitivity=0.8)
        seeker = self.pnp.create_fiducial_seeker(detection_fn=detector)

        # TODO: Handle errors here
        result = seeker.seek(starting_position=rough_position)

        world_position = result.final_position
        self.context.fiducial_measurements[board_name][fiducial_reference] = (board_position, world_position)

        self.fiducial_calibration_image = result.annotated_image
        self.report.add(
            MeasuredFiducial.create_from_result(
                result=result, board_name=board_name, fiducial_reference=fiducial_reference
            )
        )

    @workflow.action
    @override
    def save_board_pose(self, board_name: str):
        measurements = self.context.fiducial_measurements.get(board_name, {})

        if not measurements:
            return

        board_points, world_points = itertools_ext.transpose(measurements.values())
        board_pose = BoardPose.create_from_corresponding_points(
            board_points=board_points,
            world_points=world_points,
        )

        self.context.board_poses[board_name] = board_pose

        self.report.add(MeasuredBoardPose(board_name=board_name, board_pose=board_pose))

    @workflow.action
    @override
    def initialize_feeders(self) -> bool:
        self.context.initialize_feeders()
        return True

    @workflow.action
    @override
    def check_feeder_present(self, feeder_name: str) -> bool:
        feeder = self.feeders.feeders[feeder_name]

        if feeder.is_present():
            return True

        # if it's not already present, try to initialize it and check again.
        return feeder.initialize()

    @workflow.action
    @override
    def check_feeder_has_pick_xyz(self, feeder_name: str) -> bool:
        feeder = self.feeders.feeders[feeder_name]
        return feeder.pick_xyz is not None

    @workflow.action
    @override
    def move_to_feeder_pick_xyz(self, feeder_name: str):
        # TODO: Use the specific nozzle for the part/feeder instead of always using the left nozzle.
        feeder = self.feeders.feeders[feeder_name]
        if (xyz := feeder.pick_xyz) is None:
            return

        self.pnp.move_nozzle_xy("left", *xyz.xy, safe_z=True)
        self.pnp.move_nozzle_z("left", xyz.z)

    @workflow.action
    @override
    def save_feeder_pick_xyz(self, feeder_name: str):
        feeder_config = self.feeders_config.feeders[feeder_name]
        feeder = self.feeders.feeders[feeder_name]

        pick_xyz = self.pnp.nozzle_position("left")

        feeder_config.pick_xyz = pick_xyz
        feeder.pick_xyz = pick_xyz

        self.report.add(SetFeederPickXYZ(feeder_name=feeder_name, pick_xyz=pick_xyz))
