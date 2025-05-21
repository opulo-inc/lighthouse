# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import tomllib
from collections import defaultdict
from dataclasses import dataclass, field
from pathlib import Path
from typing import override

import glimmer.app.settings
from glimmer.common import itertools_ext
from glimmer.common.geometry import Angle, Vec2, Vec2Like, Vec3, Vec3Like
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.placement_pose import PlacementPose
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.vision.fiducial_detection import FiducialDetector
from glimmer.pnp.vision.part_detection import PartDetector
from glimmer.vision import VisionImage

from .externals import ILumen, ILumenFactory
from .feeders_config import FeedersConfig
from .flight_workflow import FlightWorkflow, FlightWorkflowRunner, IFlightWorkflowActions
from .job_config import BoardConfig, JobConfig, PartConfig
from .photon_feeders import PhotonFeeders
from .preflight_workflow import IPreflightWorkflowActions, PreflightWorkflow, PreflightWorkflowRunner


@dataclass
class DogfoodApp:
    lumen_factory: ILumenFactory
    settings_path: Path = Path("./dogfood-settings.toml")
    job_config_path: Path = Path("./dogfood-job.toml")
    feeders_config_path: Path = Path("./dogfood-feeders.toml")

    # TODO: We're re-using Settings from the main app, which is kind of gross. If these settings make sense in various
    # contexts (Glimmer, Leash, Dogfood, etc.), they should probably be moved to a common location. If not, each context
    # should have its own settings class. This ties in the naming for `ILumen` as well.
    _settings: glimmer.app.settings.GlimmerSettings = field(default_factory=glimmer.app.settings.GlimmerSettings)
    _lumen: ILumen = field(init=False)
    _job_config: JobConfig = field(init=False)

    _feeders_config: FeedersConfig = field(init=False)
    _feeders: PhotonFeeders = field(init=False)

    _preflight_workflow: PreflightWorkflow | None = field(init=False, default=None)
    _preflight_workflow_runner: PreflightWorkflowRunner | None = field(init=False, default=None)
    _visual_home_image: VisionImage | None = field(init=False, default=None)
    _nozzle_offset_calibration_image: VisionImage | None = field(init=False, default=None)
    _fiducial_calibration_image: VisionImage | None = field(init=False, default=None)
    _board_measurements: _PreflightBoardMeasurements = field(init=False)
    _board_poses: dict[str, BoardPose] = field(init=False, default_factory=dict)

    _flight_workflow_runner: FlightWorkflowRunner | None = field(init=False, default=None)
    _flight_workflow: FlightWorkflow | None = field(init=False, default=None)

    # STARTUP PHASE

    def startup(self):
        """Load settings and configs, connect to the machine."""
        self._startup_load_settings()
        self._startup_load_configs()
        self._startup_connect_to_machine()
        self._startup_setup_feeders()

    def _startup_load_settings(self):
        self._settings = glimmer.app.settings.load_settings(self.settings_path)

    def _startup_load_configs(self):
        self._startup_load_feeders_config()
        self._startup_load_job_config()

    def _startup_load_feeders_config(self):
        with self.feeders_config_path.open("rb") as fp:
            tomldata = tomllib.load(fp)
        self._feeders_config = FeedersConfig.create_from_tomldata(tomldata)

    def _startup_load_job_config(self):
        with self.job_config_path.open("rb") as fp:
            tomldata = tomllib.load(fp)
        self._job_config = JobConfig.create_from_tomldata(tomldata)

    def _startup_connect_to_machine(self):
        # NOTE: Dogfood connects to the machine immediately on startup, which is different from the main app and leash.
        # this means the machine (or simulator) must be connected before starting the app. This is done to keep
        # Dogfood's complexity low.
        self._lumen = self.lumen_factory(self._settings)
        self._lumen.connect()

    def _startup_setup_feeders(self):
        photonio = self._lumen.machineio.photonio()
        self._feeders = PhotonFeeders(photonio=photonio)

    # SHUTDOWN PHASE

    def shutdown(self):
        self._lumen.disconnect()
        if self._preflight_workflow_runner is not None:
            self._preflight_workflow_runner.cancel()
        if self._flight_workflow_runner is not None:
            self._flight_workflow_runner.cancel()

    # PREFLIGHT PHASE

    def get_job_config(self) -> JobConfig:
        return self._job_config

    def set_job_board_enabled(self, *, board_name: str, enabled: bool):
        self._job_config.boards[board_name].is_enabled = enabled

    def set_job_board_placement_enabled(self, *, board_name: str, placement_reference: str, enabled: bool):
        self._job_config.boards[board_name].placements[placement_reference].is_enabled = enabled

    def get_feeders_config(self) -> FeedersConfig:
        return self._feeders_config

    def set_feeders_config_feeder_enabled(self, *, feeder_name: str, enabled: bool):
        self._feeders_config.feeders[feeder_name].is_enabled = enabled

    def set_feeders_config_feeder_part(self, *, feeder_name: str, part_name: str):
        self._feeders_config.feeders[feeder_name].part_name = part_name

    def set_feeders_config_feeder_pick_xyz(self, *, feeder_name: str, pick_xyz: Vec3Like):
        self._feeders_config.feeders[feeder_name].pick_xyz = pick_xyz

    def _create_and_initialize_feeders(self):
        # NOTE: Feeders are configured and initialized here before preflight so that `_feeders_config` can be modified
        # before starting preflight.
        self._feeders.create_feeders(self._feeders_config)
        self._feeders.initialize_feeders()

    def start_preflight_workflow(self):
        assert self._preflight_workflow is None, "Preflight workflow already started"

        self._create_and_initialize_feeders()

        feeders_to_check = [feeder.name for feeder in self._feeders.enabled_feeders()]
        must_check_feeders = any(self._feeders.enabled_but_not_ready_feeders())

        self._board_measurements = _PreflightBoardMeasurements(
            board_configs=self._job_config.boards,
        )
        boards_and_fiducials_to_check = self._board_measurements.get_boards_and_fiducials_to_check()

        runner = PreflightWorkflowRunner()
        actions = PreflightWorkflowActions(app_=self, runner_=runner)
        workflow = PreflightWorkflow(
            boards_and_fiducials_to_check=boards_and_fiducials_to_check,
            feeders_to_check=feeders_to_check,
            must_check_feeders=must_check_feeders,
            actions=actions,
            must_mechanical_home=not self._lumen.pnp.is_homed(),
            must_visual_home=not self._lumen.pnp.is_xy_calibrated(),
        )

        runner.start(workflow)

        self._preflight_workflow_runner = runner
        self._preflight_workflow = workflow  # TODO: Do we need to actually track this or do we just need the runner?

    def get_preflight_workflow_prompt(self) -> None | tuple[str, tuple[str, ...]]:
        runner = self._preflight_workflow_runner
        if runner is None:
            return None

        return runner.current_prompt

    def answer_preflight_workflow_prompt(self, response: str):
        runner = self._preflight_workflow_runner
        assert runner is not None, "Preflight workflow not started"

        prompt = runner.current_prompt
        assert prompt is not None, "No prompt to respond to"

        if response == "cancel":
            runner.cancel()
            self._preflight_workflow_runner = None
            self._preflight_workflow = None
            return

        runner.answer_prompt(response)

        # Once preflight is finished, we can start the job.
        if runner.is_complete():
            self._preflight_workflow_runner = None
            self._preflight_workflow = None
            self._board_poses = self._board_measurements.estimate_poses()
            self.start_flight_workflow()

    # NOTE: None of the machine movement methods check that we're still in preflight, so it's possible to call them
    # whenever. This is just done to keep Dogfood simple.

    def mechanical_home(self):
        self._lumen.pnp.home()

    def visual_home(self):
        result = self._lumen.pnp.calibrate_xy()
        self._visual_home_image = result.image

    def get_visual_home_image(self) -> VisionImage | None:
        return self._visual_home_image

    def get_head_position(self) -> Vec2:
        return self._lumen.pnp.head_position()

    def jog_head(self, d_xy: Vec2Like):
        self._lumen.pnp.move_xy_relative(*d_xy, safe_z=True)

    def get_nozzle_position(self, nozzle: str) -> Vec3:
        return self._lumen.pnp.nozzle_position(nozzle)

    def jog_nozzle(self, nozzle: str, d_xyz: Vec3Like):
        d_xyz = Vec3(d_xyz)
        self._lumen.pnp.move_nozzle_xy_relative(nozzle, *d_xyz.xy, safe_z=True)
        self._lumen.pnp.move_nozzle_z_relative(nozzle, d_xyz.z)

    def calibrate_nozzle_offset(self, nozzle: str):
        result = self._lumen.pnp.calibrate_nozzle_offset(nozzle)
        self._nozzle_offset_calibration_image = result.image

    def get_nozzle_offset_calibration_image(self) -> VisionImage | None:
        return self._nozzle_offset_calibration_image

    def check_feeder_present(self, feeder_name: str) -> bool:
        feeder = self._feeders.feeders[feeder_name]

        if feeder.is_present():
            return True

        # if it's not already present, try to initialize it and check again.
        return feeder.initialize()

    def get_feeder_pick_xyz(self, feeder_name: str) -> Vec3 | None:
        feeder = self._feeders.feeders[feeder_name]
        return feeder.pick_xyz

    def move_to_feeder_pick_xyz(self, feeder_name: str):
        feeder = self._feeders.feeders[feeder_name]
        xyz = feeder.pick_xyz

        if xyz is None:
            return

        self._lumen.pnp.move_nozzle_xy("left", *xyz.xy, safe_z=True)
        self._lumen.pnp.move_nozzle_z("left", xyz.z)

    def save_feeder_pick_xyz(self, feeder_name: str):
        feeder_config = self._feeders_config.feeders[feeder_name]
        feeder = self._feeders.feeders[feeder_name]
        pick_xyz = self._lumen.pnp.nozzle_position("left")
        feeder_config.pick_xyz = pick_xyz
        feeder.pick_xyz = pick_xyz

    def jog_feeder(self, feeder_name: str, dd: float): ...

    def calibrate_fiducial(self, board_name: str, fiducial_reference: str):
        # TODO: Allow using the head position instead of the rough fiducial position
        rough_position = self._board_measurements.get_fiducial_rough_world_position(
            board_name=board_name, fiducial_reference=fiducial_reference
        )

        # TODO: pull diameter, light sensitivity, and iterations from job
        detector = FiducialDetector(diameter_mm=1.1, light_sensitivity=0.8)
        seeker = self._lumen.pnp.create_fiducial_seeker(detection_fn=detector)

        # TODO: Handle errors here
        result = seeker.seek(starting_position=rough_position)

        self._board_measurements.add_fiducial_measurement(
            board_name=board_name,
            fiducial_reference=fiducial_reference,
            world_position=result.next_measurement_position,
        )

        self._fiducial_calibration_image = result.image

    def get_fiducial_image(self) -> VisionImage | None:
        return self._fiducial_calibration_image

    # FLIGHT PHASE

    def start_flight_workflow(self):
        assert self._flight_workflow is None, "Flight already started"

        # TODO: Check that preflight was run and is complete?
        # TODO: Check invariants - make sure poses are set, feeders are available, etc.

        self._flight_workflow_runner = FlightWorkflowRunner()
        self._flight_workflow = FlightWorkflow(
            actions=FlightWorkflowActions(
                runner_=self._flight_workflow_runner,
                pnp_=self._lumen.pnp,
                feeders_=self._feeders,
            ),
            config=self._job_config,
            pnp=self._lumen.pnp,
            board_poses=self._board_poses,
        )
        return self._flight_workflow_runner.start(self._flight_workflow)

    def advance_flight_workflow(self) -> str | None:
        runner = self._flight_workflow_runner
        assert runner is not None, "Flight workflow not started"

        if runner.is_complete() or runner.was_cancelled():
            return None

        progress = runner.advance()

        return progress

    def cancel_flight_workflow(self) -> str | None:
        runner = self._flight_workflow_runner
        assert runner is not None, "Flight workflow not started"

        runner.cancel()

    def get_flight_workflow_progress(self) -> str | None:
        runner = self._flight_workflow_runner
        if runner is None:
            return None

        return runner.current_progress


@dataclass
class PreflightWorkflowActions(IPreflightWorkflowActions):
    app_: DogfoodApp
    runner_: PreflightWorkflowRunner

    @override
    async def prompt(self, message: str, options: tuple[str, ...]) -> str:
        return await self.runner_.prompt(message, options)

    @override
    def mechanical_home(self):
        self.app_.mechanical_home()

    @override
    def visual_home(self):
        self.app_.visual_home()

    @override
    def calibrate_nozzle_offset(self, nozzle: str):
        self.app_.calibrate_nozzle_offset(nozzle)

    @override
    def calibrate_fiducial(self, board: str, reference: str):
        self.app_.calibrate_fiducial(board, reference)

    @override
    def check_feeder_present(self, feeder_name: str) -> bool:
        return self.app_.check_feeder_present(feeder_name)

    @override
    def check_feeder_has_pick_xyz(self, feeder_name: str) -> bool:
        return self.app_.get_feeder_pick_xyz(feeder_name) is not None

    @override
    def move_to_feeder_pick_xyz(self, feeder_name: str):
        return self.app_.move_to_feeder_pick_xyz(feeder_name)

    @override
    def save_feeder_pick_xyz(self, feeder_name: str):
        return self.app_.save_feeder_pick_xyz(feeder_name)


@dataclass
class _PreflightBoardMeasurements:
    board_configs: dict[str, BoardConfig]
    fiducial_measurements: dict[str, dict[str, tuple[Vec2, Vec2]]] = field(
        default_factory=lambda: defaultdict(dict), init=False
    )

    def get_boards_and_fiducials_to_check(self):
        return {
            board.name: [fiducial.reference for fiducial in board.fiducials()]
            for board in self.board_configs.values()
            if board.is_enabled
        }

    def get_fiducial_rough_world_position(self, board_name: str, fiducial_reference: str) -> Vec2:
        board_config = self.board_configs[board_name]
        fiducial_config = board_config.placements[fiducial_reference]
        rough_board_pose = board_config.rough_pose()
        rough_fiducial_pose = PlacementPose(fiducial_config.info, board_pose=rough_board_pose)
        return rough_fiducial_pose.world_position()

    def add_fiducial_measurement(self, board_name: str, fiducial_reference: str, world_position: Vec2):
        board_position = self.board_configs[board_name].placements[fiducial_reference].info.position
        self.fiducial_measurements[board_name][fiducial_reference] = (board_position, world_position)

    def estimate_poses(self) -> dict[str, BoardPose]:
        board_poses = {}
        for board_name, measurements in self.fiducial_measurements.items():
            board_points, world_points = itertools_ext.transpose(measurements.values())
            board_poses[board_name] = BoardPose.create_from_corresponding_points(
                board_points=board_points,
                world_points=world_points,
            )
        return board_poses


@dataclass
class FlightWorkflowActions(IFlightWorkflowActions):
    runner_: FlightWorkflowRunner
    pnp_: PickAndPlace
    feeders_: PhotonFeeders

    @override
    async def report_progress(self, message: str) -> None:
        await self.runner_.report_progress(message)

    @override
    def park(self) -> None:
        self.pnp_.move_xy(*self.pnp_.settings.homing_fiducial_position, safe_z=True)

    @override
    def feed_part(self, part_name: str) -> Vec3:
        return self.feeders_.feed_part(part_name)

    @override
    def pick(self, nozzle: str, xyz: Vec3) -> None:
        self.pnp_.pick_part(nozzle=nozzle, x=xyz.x, y=xyz.y, z=xyz.z)

    @override
    def visual_align(self, nozzle: str, part_config: PartConfig, target_rotation: Angle) -> None:
        detector = PartDetector(
            part_diameter_mm=part_config.diameter(),
            light_sensitivity=part_config.light_sensitivity,
        )

        # TODO: Check result/errors
        result = self.pnp_.align_part(
            nozzle=nozzle,
            detector=detector,
            target_rotation=target_rotation,
        )
        result.create_timeline_chart().save("align.png")

    @override
    def nonvisual_align(self, nozzle: str, target_rotation: Angle) -> None:
        self.pnp_.rotate_nozzle(nozzle=nozzle, rotation=target_rotation)
        self.pnp_.capture_unaligned_part_pose(nozzle=nozzle)

    @override
    def place(self, nozzle: str, xy: Vec2) -> None:
        self.pnp_.place_posed_part(
            nozzle=nozzle,
            x=xy.x,
            y=xy.y,
            z=self.pnp_.settings.workplane_z,
        )
