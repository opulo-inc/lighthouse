# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import dataclasses
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import ClassVar, override

from glimmer.common import itertools_ext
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


@dataclass(kw_only=True)
class PreflightUIState(preflight_workflow.State):
    pass


@dataclass
class PreflightActivity(IActivity):
    name: ClassVar[str] = "preflight"
    context: ActivityContext

    _workflow: preflight_workflow.Workflow = field(init=False)
    _workflow_state: preflight_workflow.State = field(init=False, default_factory=preflight_workflow.State)
    _workflow_model: _WorkflowModel = field(init=False)
    _workflow_runner: preflight_workflow.Runner = field(init=False)

    def __post_init__(self):
        self._workflow_model = _WorkflowModel(state=self._workflow_state, context=self.context)
        self._workflow = preflight_workflow.Workflow(model=self._workflow_model)
        self._workflow_runner = preflight_workflow.Runner(self._workflow)

    @override
    def enter(self) -> None:
        self._notify_state_changed()
        self._step()

    @override
    def exit(self) -> None:
        self._workflow_runner.cancel()
        self._notify_state_changed()

    def get_ui_state(self) -> PreflightUIState:
        state = self._workflow_model.state
        return PreflightUIState(**dataclasses.asdict(state))

    def _notify_state_changed(self):
        self.context.on_state_changed.fire()

    def _step(self) -> workflow.IAction | None:
        # Step through the workflow, running any action methods until we reach a prompt or the end of the workflow.
        # Stepping through this way lets us update the UI state before and after each action, which could be
        # long-running function.
        action = None

        for action in self._workflow_runner.continue_until_prompt():
            # HACK/TODO: This is a little gross because it calls directly into the model to set some state. Ideally,
            # setting the "current_action" state property would be handled internally as the model works through its
            # actions.
            self._workflow_model.set_current_action(action.name)
            self._notify_state_changed()

        # TODO: Figure out a better way to communicate this.
        if self._workflow_runner.complete():
            action = None
            self._workflow_model.set_current_action(None)
            self._notify_state_changed()

        return action

    def answer_prompt(self, response: str) -> None:
        self._workflow_model.answer_prompt(response)
        self._step()

    def cancel(self) -> None:
        self.context.activity_manager.change_activity("default")

    def jog_xy(self, which: preflight_workflow.JoggerName, xy: Vec2Like):
        pnp = self.context.lumen.pnp

        match which:
            case "left" | "right":
                pnp.move_nozzle_xy(which, *xy, safe_z=True)
            case "head":
                pnp.move_xy(*xy, safe_z=True)

        self._workflow_state.was_jogged = True
        self._notify_state_changed()

    def jog_xyz(self, which: preflight_workflow.JoggerName, xyz: Vec3Like):
        pnp = self.context.lumen.pnp

        xyz = Vec3(xyz)

        match which:
            case "left" | "right":
                pnp.move_nozzle_xy(which, *xyz.xy, safe_z=False)
                pnp.move_nozzle_z(which, xyz.z)
            case "head":
                pnp.move_xy(*xyz.xy, safe_z=True)

        self._workflow_state.was_jogged = True
        self._notify_state_changed()

    def jog_safe_z(self):
        pnp = self.context.lumen.pnp
        pnp.move_safe_z()

        self._workflow_state.was_jogged = True
        self._notify_state_changed()

    def jog_feeder(self, feeder_name: str, dd: float): ...

    def start_flight(self) -> None:
        # TODO: Check that preflight is complete before starting flight.
        self.context.activity_manager.change_activity("flight")


@dataclass(kw_only=True, slots=True)
class _WorkflowModel(preflight_workflow.BaseModel):
    state: preflight_workflow.State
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
        was_jogged = self.state.was_jogged
        self.state.current_detection_error = None

        try:
            result = self.pnp.calibrate_xy(use_current_position=was_jogged)

        except (PickAndPlaceError, DetectionError) as err:
            # TODO: This should still be added to the report.
            self.state.current_detection_error = str(err)
            return False

        finally:
            self.state.last_measurement_position = self.pnp.head_position()
            self.state.was_jogged = False

        self.report.add(VisuallyHomed.create_from_result(result))
        self.context.set_vision_snapshot(result.annotated_image)

        return True

    @workflow.action
    @override
    def calibrate_nozzle_offset(self, nozzle: str) -> bool:
        was_jogged = self.state.was_jogged
        self.state.current_detection_error = None

        try:
            result = self.pnp.calibrate_nozzle_offset(nozzle, use_current_position=was_jogged)

        except (PickAndPlaceError, DetectionError) as err:
            # TODO: This should still be added to the report.
            self.state.current_detection_error = str(err)
            return False

        finally:
            self.state.last_measurement_position = self.pnp.nozzle_position(nozzle).xy
            self.state.was_jogged = False

        self.report.add(CalibratedNozzleOffset.create_from_result(result=result, nozzle=nozzle))
        self.context.set_vision_snapshot(result.annotated_image)

        return True

    @workflow.action
    @override
    def measure_board_fiducial(self, board_name: str, fiducial_reference: str) -> bool:
        was_jogged = self.state.was_jogged
        self.state.current_detection_error = None

        rough_pose = self.job_config.boards[board_name].fiducial_rough_pose(fiducial_reference)
        board_position = rough_pose.local_position

        rough_position = rough_pose.world_position if not was_jogged else self.pnp.head_position()

        # TODO: pull diameter, light sensitivity, and iterations from configuration
        detector = FiducialDetector(diameter_mm=1.1, light_sensitivity=0.8)
        seeker = self.pnp.create_fiducial_seeker(detection_fn=detector)

        # TODO: Handle errors here
        try:
            result = seeker.seek(starting_position=rough_position)

        except (PickAndPlaceError, DetectionError) as err:
            # TODO: This should still be added to the report.
            self.state.current_detection_error = str(err)
            return False

        finally:
            self.state.last_measurement_position = self.pnp.head_position()
            self.state.was_jogged = False

        world_position = result.final_position
        self.context.fiducial_measurements[board_name][fiducial_reference] = (board_position, world_position)

        self.report.add(
            MeasuredFiducial.create_from_result(
                result=result, board_name=board_name, fiducial_reference=fiducial_reference
            )
        )
        self.context.set_vision_snapshot(result.annotated_image)

        return True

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
