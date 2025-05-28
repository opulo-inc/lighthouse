# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import tomllib
from collections import defaultdict
from dataclasses import InitVar, dataclass, field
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

from . import flight_workflow, preflight_workflow
from .externals import ILumen, ILumenFactory
from .feeders_config import FeedersConfig
from .job_config import JobConfig, PartConfig
from .job_report import JobReport
from .photon_feeders import PhotonFeeders


@dataclass
class DogfoodApp:
    lumen_factory: InitVar[ILumenFactory]
    settings_path: InitVar[Path] = Path("./dogfood-settings.toml")
    job_config_path: InitVar[Path] = Path("./dogfood-job.toml")
    feeders_config_path: InitVar[Path] = Path("./dogfood-feeders.toml")

    _lumen: ILumen = field(init=False)
    _job_config: JobConfig = field(init=False)
    _job_report: JobReport = field(init=False)

    _feeders_config: FeedersConfig = field(init=False)
    _feeders: PhotonFeeders = field(init=False)

    _preflight_workflow: preflight_workflow.PreflightWorkflow | None = field(init=False, default=None)
    _preflight_workflow_runner: preflight_workflow.PreflightWorkflowRunner | None = field(init=False, default=None)
    _visual_home_image: VisionImage | None = field(init=False, default=None)
    _nozzle_offset_calibration_image: VisionImage | None = field(init=False, default=None)
    _fiducial_calibration_image: VisionImage | None = field(init=False, default=None)
    _board_poses: dict[str, BoardPose] = field(init=False, default_factory=dict)

    _flight_workflow_runner: flight_workflow.FlightWorkflowRunner | None = field(init=False, default=None)
    _flight_workflow: flight_workflow.FlightWorkflow | None = field(init=False, default=None)

    # CONSTRUCTION

    def __post_init__(
        self, lumen_factory: ILumenFactory, settings_path: Path, job_config_path: Path, feeders_config_path: Path
    ):
        # TODO: We're re-using Settings from the main app, which is kind of gross. If these settings make sense in various
        # contexts (Glimmer, Leash, Dogfood, etc.), they should probably be moved to a common location. If not, each context
        # should have its own settings class. This ties in the naming for `ILumen` as well.

        settings = glimmer.app.settings.load_settings(settings_path)
        self._lumen = lumen_factory(settings)
        self._feeders = PhotonFeeders(photonio=self._lumen.machineio.photonio())

        with feeders_config_path.open("rb") as fp:
            tomldata = tomllib.load(fp)
        self._feeders_config = FeedersConfig.create_from_tomldata(tomldata)

        with job_config_path.open("rb") as fp:
            tomldata = tomllib.load(fp)
        self._job_config = JobConfig.create_from_tomldata(tomldata)
        self._job_report = JobReport(config=self._job_config)

    #
    # Startup phase
    #

    def startup(self):
        """Connects to the machine, sets up feeders."""
        # NOTE: Dogfood connects to the machine immediately on startup, which is different from the main app and leash.
        # this means the machine (or simulator) must be physically connected before starting the app. This is done to
        # keep Dogfood's complexity low.
        self._lumen.connect()
        self.initialize_feeders()

    def initialize_feeders(self):
        self._feeders.create_feeders(self._feeders_config)
        self._feeders.initialize_feeders()

    #
    # Shutdown phase
    #

    def shutdown(self):
        self._lumen.disconnect()
        if self._preflight_workflow_runner is not None:
            self._preflight_workflow_runner.cancel()
        if self._flight_workflow_runner is not None:
            self._flight_workflow_runner.cancel()

    #
    # Methods available in all phases.
    #

    def get_job_config(self) -> JobConfig:
        # NOTE: This currently returns a *mutable* job config, though this should be considered read-only. Modifying
        # the job should be done through the mutation methods below.
        return self._job_config

    def get_job_report(self) -> JobReport:
        return self._job_report

    #
    # Preflight phase
    #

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

    def start_preflight_workflow(self) -> None:
        runner = self._preflight_workflow_runner
        if runner is not None and runner.done():
            # If the workflow is done, start a new one.
            self._preflight_workflow_runner = None
            self._preflight_workflow = None

        assert self._preflight_workflow is None, "Preflight workflow already started"

        # NOTE: Feeders are re-configured and initialized here in case `_feeders_config` was modified after startup.
        self.initialize_feeders()

        feeders_to_check = [feeder.name for feeder in self._feeders.enabled_feeders()]
        must_check_feeders = any(self._feeders.enabled_but_not_ready_feeders())

        actions = PreflightActions(app_=self)
        workflow = preflight_workflow.PreflightWorkflow(
            boards_and_fiducials_to_check=actions.get_boards_and_fiducials_to_check_(),
            feeders_to_check=feeders_to_check,
            must_check_feeders=must_check_feeders,
            actions=actions,
            must_mechanical_home=not self._lumen.pnp.is_homed(),
            must_visual_home=not self._lumen.pnp.is_xy_calibrated(),
        )
        runner = preflight_workflow.PreflightWorkflowRunner(workflow)

        runner.advance()

        self._preflight_workflow_runner = runner
        # TODO: Do we need to actually track this or do we just need the runner?
        self._preflight_workflow = workflow

    def get_preflight_workflow_prompt(self) -> preflight_workflow.Prompt | None:
        runner = self._preflight_workflow_runner
        if runner is None:
            return None

        return runner.current_prompt

    def answer_preflight_workflow_prompt(self, response: str) -> None:
        runner = self._preflight_workflow_runner
        assert runner is not None, "Preflight workflow not started"

        runner.answer_prompt(response)

    def skip_preflight_workflow(self) -> None:
        runner = self._preflight_workflow_runner
        assert runner is not None, "Preflight workflow not started"

        runner.skip_all()

    # NOTE: None of the machine movement methods check that we're still in preflight, so it's possible to call them
    # whenever. This is just done to keep Dogfood simple.
    # TODO: How much of these should be exposed at the app level? Does the UI ever need to call these directly or
    # does it just need to do so through the workflow? If the latter, we could move these to the workflow actions
    # except for jogging.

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
        # TODO: Use the specific nozzle for the part/feeder instead of always using the left nozzle.
        if (xyz := self.get_feeder_pick_xyz(feeder_name)) is None:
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

    def get_fiducial_rough_world_position(self, board_name: str, fiducial_reference: str) -> Vec2:
        board_config = self._job_config.boards[board_name]
        fiducial_config = board_config.placements[fiducial_reference]
        rough_board_pose = board_config.rough_pose()
        rough_fiducial_pose = PlacementPose(fiducial_config.info, board_pose=rough_board_pose)
        return rough_fiducial_pose.world_position()

    def calibrate_fiducial(self, board_name: str, fiducial_reference: str) -> Vec2:
        # TODO: Allow using the head position instead of the rough fiducial position
        rough_position = self.get_fiducial_rough_world_position(
            board_name=board_name, fiducial_reference=fiducial_reference
        )

        # TODO: pull diameter, light sensitivity, and iterations from job
        detector = FiducialDetector(diameter_mm=1.1, light_sensitivity=0.8)
        seeker = self._lumen.pnp.create_fiducial_seeker(detection_fn=detector)

        # TODO: Handle errors here
        result = seeker.seek(starting_position=rough_position)

        self._fiducial_calibration_image = result.image
        return result.next_measurement_position

    def get_fiducial_image(self) -> VisionImage | None:
        return self._fiducial_calibration_image

    def get_rough_board_pose(self, board_name: str) -> BoardPose:
        return self._job_config.boards[board_name].rough_pose()

    def get_measured_board_pose(self, board_name: str) -> BoardPose | None:
        return self._board_poses.get(board_name)

    def save_board_pose(self, board_name: str, pose: BoardPose):
        self._board_poses[board_name] = pose

    #
    # Flight phase
    #

    def start_flight_workflow(self) -> None:
        preflight_runner = self._preflight_workflow_runner
        assert preflight_runner is not None, "preflight must be run before flight"
        assert preflight_runner.complete(), "preflight must be complete before flight"
        assert self._flight_workflow is None, "flight already started"

        # Clear preflight
        self._preflight_workflow_runner = None
        self._preflight_workflow = None

        # TODO: Check invariants - make sure board poses are set, feeders are available, etc.

        board_poses = {
            board_name: self.get_measured_board_pose(board_name) or self.get_rough_board_pose(board_name)
            for board_name in self._job_config.enabled_boards()
        }

        self._flight_workflow = flight_workflow.FlightWorkflow(
            actions=FlightWorkflowActions(
                report=self._job_report,
                config=self._job_config,
                pnp=self._lumen.pnp,
                feeders=self._feeders,
            ),
            config=self._job_config,
            board_poses=board_poses,
        )
        self._flight_workflow_runner = flight_workflow.FlightWorkflowRunner(self._flight_workflow)

    def advance_flight_workflow(self) -> flight_workflow.ProgressReport | None:
        runner = self._flight_workflow_runner
        assert runner is not None, "flight workflow not started"
        progress = runner.advance()
        return progress

    def cancel_flight_workflow(self) -> None:
        runner = self._flight_workflow_runner
        assert runner is not None, "flight workflow not started"
        runner.cancel()

    def get_flight_workflow_progress(self) -> flight_workflow.ProgressReport | None:
        runner = self._flight_workflow_runner
        if runner is None:
            return None
        return runner.current_progress


@dataclass
class PreflightActions(preflight_workflow.IActions):
    app_: DogfoodApp
    fiducial_measurements_: dict[str, dict[str, tuple[Vec2, Vec2]]] = field(
        default_factory=lambda: defaultdict(dict), init=False
    )

    def board_configs_(self):
        return self.app_.get_job_config().enabled_boards()

    def get_boards_and_fiducials_to_check_(self):
        board_configs = self.board_configs_()
        return {
            board.name: [fiducial.reference for fiducial in board.fiducials()]
            for board in board_configs.values()
            if board.is_enabled
        }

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
    def measure_board_fiducial(self, board_name: str, fiducial_reference: str):
        board_configs = self.board_configs_()
        board_position = board_configs[board_name].placements[fiducial_reference].info.position

        world_position = self.app_.calibrate_fiducial(board_name, fiducial_reference)

        self.fiducial_measurements_[board_name][fiducial_reference] = (board_position, world_position)

    @override
    def save_board_pose(self, board_name: str):
        measurements = self.fiducial_measurements_.get(board_name, {})

        if not measurements:
            return

        board_points, world_points = itertools_ext.transpose(measurements.values())
        pose = BoardPose.create_from_corresponding_points(
            board_points=board_points,
            world_points=world_points,
        )

        self.app_.save_board_pose(board_name, pose)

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
class FlightWorkflowActions(flight_workflow.IActions):
    pnp: PickAndPlace
    feeders: PhotonFeeders
    config: JobConfig
    report: JobReport
    current_board_name: str | None = field(default=None, init=False)
    current_placement_reference: str | None = field(default=None, init=False)
    last_feeder_name: str | None = field(default=None, init=False)

    @override
    def on_board_started(self, board_name: str, board_pose: BoardPose) -> None:
        self.current_board_name = board_name
        self.report.add_board_started(board_name=board_name, board_pose=board_pose)

    @override
    def on_board_finished(self, board_name: str) -> None:
        self.report.add_board_finished(board_name=board_name)

    @override
    def on_placement_started(self, board_name: str, placement_reference: str, placement_pose: PlacementPose) -> None:
        self.current_board_name = board_name
        self.current_placement_reference = placement_reference
        self.report.add_placement_started(
            board_name=board_name, placement_reference=placement_reference, placement_pose=placement_pose
        )

    @override
    def on_placement_finished(self, board_name: str, placement_reference: str) -> None:
        self.current_placement_reference = None
        self.report.add_placement_finished(board_name=board_name, placement_reference=placement_reference)

    @override
    def park(self) -> None:
        self.pnp.move_xy(*self.pnp.settings.homing_fiducial_position, safe_z=True)

    @override
    def feed_part(self, part_name: str) -> Vec3:
        result = self.feeders.feed_part(part_name)
        self.report.add_feed(
            board_name=self.current_board_name or "",
            placement_reference=self.current_placement_reference or "",
            feeder_name=result.feeder_name,
            pick_xyz=result.pick_xyz,
        )
        self.last_feeder_name = result.feeder_name
        return result.pick_xyz

    @override
    def pick(self, nozzle: str, xyz: Vec3) -> None:
        self.pnp.pick_part(nozzle=nozzle, x=xyz.x, y=xyz.y, z=xyz.z)
        self.report.add_pick(
            board_name=self.current_board_name or "",
            placement_reference=self.current_placement_reference or "",
            nozzle=nozzle,
            feeder_name=self.last_feeder_name or "",
            pick_xyz=xyz,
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
        self.report.add_visual_align(
            board_name=self.current_board_name or "",
            placement_reference=self.current_placement_reference or "",
            nozzle=nozzle,
            result=result,
        )

    @override
    def nonvisual_align(self, nozzle: str, target_rotation: Angle) -> None:
        self.pnp.rotate_nozzle(nozzle=nozzle, rotation=target_rotation)
        self.pnp.capture_unaligned_part_pose(nozzle=nozzle)
        self.report.add_nonvisual_align(
            board_name=self.current_board_name or "",
            placement_reference=self.current_placement_reference or "",
            nozzle=nozzle,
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
        self.report.add_place(
            board_name=self.current_board_name or "",
            placement_reference=self.current_placement_reference or "",
            nozzle=nozzle,
            place_xyz=xyz,
        )
