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
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.vision.fiducial_detection import FiducialDetector

from .activity_context import ActivityContext
from .preflight_workflow import IComponent, PreflightWorkflow, PreflightWorkflowRunner, Prompt


@dataclass
class PreflightUIState:
    prompt: Prompt | None = None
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

    _workflow: PreflightWorkflow = field(init=False)
    _runner: PreflightWorkflowRunner = field(init=False)
    _actions: _Actions = field(init=False)

    def __post_init__(self):
        self._actions = _Actions(context=self.context)
        self._workflow = PreflightWorkflow(component=self._actions)
        self._runner = PreflightWorkflowRunner(self._workflow)

    @override
    def enter(self) -> None:
        # TODO: Avoid running this during enter, maybe do it during the workflow itself.
        self.context.initialize_feeders()
        self._runner.advance()
        self.context.on_state_changed.fire()

    @override
    def exit(self) -> None:
        self._runner.cancel()
        self.context.on_state_changed.fire()

    def get_ui_state(self) -> PreflightUIState:
        return PreflightUIState(
            prompt=self._runner.current_prompt,
            mechanical_home_checked=self._workflow.mechanical_home_checked,
            visual_home_checked=self._workflow.visual_home_checked,
            nozzle_offsets_checked=self._workflow.nozzle_offsets_checked,
            feeders_checked=self._workflow.feeders_checked,
            boards_checked=self._workflow.boards_checked,
            complete=self._workflow.complete,
        )

    def get_prompt(self) -> Prompt | None:
        return self._runner.current_prompt

    def answer_prompt(self, response: str) -> Prompt | None:
        prompt = self._runner.answer_prompt(response)
        self.context.on_state_changed.fire()
        return prompt

    def skip(self) -> None:
        self._runner.skip_all()
        self.context.on_state_changed.fire()

    def cancel(self) -> None:
        self.context.activity_manager.change_activity("default")

    def get_visual_home_image(self) -> str | None:
        if (image := self._actions.visual_home_image) is None:
            return None
        return image.to_image().to_data_url("image/png")

    def get_nozzle_offset_calibration_image(self) -> str | None:
        if (image := self._actions.nozzle_offset_calibration_image) is None:
            return None
        return image.to_image().to_data_url("image/png")

    def get_fiducial_image(self) -> SupportsToImage | None:
        return self._actions.fiducial_calibration_image

    def jog_head(self, d_xy: Vec2Like):
        self.context.lumen.pnp.move_xy_relative(*d_xy, safe_z=True)
        self.context.on_state_changed.fire()

    def jog_nozzle(self, nozzle: str, d_xyz: Vec3Like):
        d_xyz = Vec3(d_xyz)
        self.context.lumen.pnp.move_nozzle_xy_relative(nozzle, *d_xyz.xy, safe_z=True)
        self.context.lumen.pnp.move_nozzle_z_relative(nozzle, d_xyz.z)
        self.context.on_state_changed.fire()

    def jog_feeder(self, feeder_name: str, dd: float): ...

    def start_flight(self) -> None:
        # TODO: Check that preflight is complete before starting flight.
        self.context.activity_manager.change_activity("flight")


@dataclass(kw_only=True)
class _Actions(IComponent):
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

    @override
    def mechanical_home(self):
        self.pnp.home()
        self.report.add(MechanicallyHomed())

    @override
    def visual_home(self):
        result = self.pnp.calibrate_xy()
        self.visual_home_image = result.annotated_image
        self.report.add(VisuallyHomed.create_from_result(result))

    @override
    def calibrate_nozzle_offset(self, nozzle: str):
        result = self.pnp.calibrate_nozzle_offset(nozzle)
        self.nozzle_offset_calibration_image = result.annotated_image
        self.report.add(CalibratedNozzleOffset.create_from_result(result=result, nozzle=nozzle))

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

    @override
    def check_feeder_present(self, feeder_name: str) -> bool:
        feeder = self.feeders.feeders[feeder_name]

        if feeder.is_present():
            return True

        # if it's not already present, try to initialize it and check again.
        return feeder.initialize()

    @override
    def check_feeder_has_pick_xyz(self, feeder_name: str) -> bool:
        feeder = self.feeders.feeders[feeder_name]
        return feeder.pick_xyz is not None

    @override
    def move_to_feeder_pick_xyz(self, feeder_name: str):
        # TODO: Use the specific nozzle for the part/feeder instead of always using the left nozzle.
        feeder = self.feeders.feeders[feeder_name]
        if (xyz := feeder.pick_xyz) is None:
            return

        self.pnp.move_nozzle_xy("left", *xyz.xy, safe_z=True)
        self.pnp.move_nozzle_z("left", xyz.z)

    @override
    def save_feeder_pick_xyz(self, feeder_name: str):
        feeder_config = self.feeders_config.feeders[feeder_name]
        feeder = self.feeders.feeders[feeder_name]

        pick_xyz = self.pnp.nozzle_position("left")

        feeder_config.pick_xyz = pick_xyz
        feeder.pick_xyz = pick_xyz

        self.report.add(SetFeederPickXYZ(feeder_name=feeder_name, pick_xyz=pick_xyz))
