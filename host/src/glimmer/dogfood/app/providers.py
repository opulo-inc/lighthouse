# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import override

from loglady import Logger

from glimmer.cameraio import ICameraIO
from glimmer.common import logging
from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app.feeders.photon_feeders import PhotonFeeders
from glimmer.dogfood.app.job import Job, JobConfig
from glimmer.dogfood.app.settings import Settings
from glimmer.dogfood.framework import Err, Ok
from glimmer.machineio import IMachineIO
from glimmer.photonio import PhotonIO
from glimmer.pnp import PickAndPlace, PickAndPlaceError
from glimmer.pnp._pnp_robots import BottomCameraCalibrationRobot
from glimmer.pnp.calibration.bottom_camera_calibration import BottomCameraCalibrator
from glimmer.pnp.errors import DetectionError
from glimmer.pnp.vision.nozzle_detection import NozzleDetector

from . import preflight
from .common.jogger import pnp_robots
from .preflight.check_boards import Board
from .preflight.check_bottom_camera import CameraCalibrationResult
from .preflight.check_feeders import Feeder
from .preflight.workflows import measure_fiducial_workflow, measure_nozzle_xy_workflow, measure_nozzle_xyz_workflow


@dataclass(kw_only=True, slots=True, frozen=True)
class AppProvider:
    pnp: PickAndPlace
    cameraio: ICameraIO
    machineio: IMachineIO
    settings: Settings

    @property
    def photonio(self) -> PhotonIO:
        return self.machineio.photonio()


@dataclass(kw_only=True, slots=True, frozen=True)
class PreflightProvider(preflight.IProvider):
    pnp_: PickAndPlace
    job_: Job
    feeders_: PhotonFeeders
    log_: Logger = field(init=False, repr=False, default_factory=lambda: logging.bind(prefix="prefight-provider"))

    @classmethod
    def create(cls, *, app_provider: AppProvider, job_config: JobConfig):
        job = Job(config=job_config)

        feeders = PhotonFeeders.create_from_config(
            photonio=app_provider.photonio,
            feeder_configs=job.config.photon_feeders,
        )

        return cls(
            pnp_=app_provider.pnp,
            job_=job,
            feeders_=feeders,
        )

    @override
    def must_mechanical_home(self) -> bool:
        return not self.pnp_.is_homed()

    @override
    def prepare_for_mechanical_home(self) -> None:
        self.pnp_.disable_steppers()

    @override
    def mechanical_home(self):
        try:
            self.pnp_.home()
        except PickAndPlaceError as err:
            return Err(err)
        else:
            return Ok(None)

    @override
    def must_visual_home(self) -> bool:
        return not self.pnp_.is_xy_calibrated()

    @override
    def get_visual_home_fiducial(self):
        return measure_fiducial_workflow.Fiducial(
            name="primary",
            position=self.pnp_.settings.homing_fiducial_position,
        )

    @override
    def measure_visual_home_fiducial(self, starting_position, options):
        try:
            result = self.pnp_.measure_visual_home_fiducial(
                starting_position=starting_position,
                diameter=options.diameter,
                light_sensitivity=options.light_sensitivity,
                margin=options.margin,
            )
        except DetectionError as err:
            return Err(measure_fiducial_workflow.MeasureError(err.message, image=err.image, error=err))
        except PickAndPlaceError as err:
            return Err(measure_fiducial_workflow.MeasureError(err.message, error=err))
        else:
            return Ok(
                measure_fiducial_workflow.Measurement(
                    position=result.final_position,
                    image=result.annotated_image,
                )
            )

    @override
    def save_visual_home_fiducial(self, fiducial):
        self.pnp_.save_visual_home_position(fiducial.position)

    @override
    def create_visual_home_robot(self):
        return pnp_robots.PnPHeadXYRobot(self.pnp_, uncalibrated=True)

    @override
    def get_primary_nozzle(self):
        offset = self.pnp_.settings.nozzles["left"].offset
        homing_fiducial_position = Vec3(self.pnp_.settings.homing_fiducial_position, self.pnp_.settings.workplane_z)

        return measure_nozzle_xyz_workflow.NozzleXYZ.create_from_reference_and_offset(
            name="left",
            reference_position=homing_fiducial_position,
            offset=offset,
        )

    @override
    def get_secondary_nozzle(self):
        offset = self.pnp_.settings.nozzles["right"].offset
        bottom_camera_position = self.pnp_.bottom_camera_position()

        return measure_nozzle_xy_workflow.NozzleXY.create_from_reference_and_offset(
            name="right",
            reference_position=bottom_camera_position,
            offset=offset,
        )

    @override
    def must_calibrate_primary_nozzle(self) -> bool:
        # TODO: This should return True on first startup, but be optional after.
        return True

    @override
    def must_calibrate_secondary_nozzle(self) -> bool:
        # TODO: This should return True if the bottom camera was re-calibrated but be optional after.
        return True

    @override
    def clear_nozzle_rotation(self, name: str):
        self.pnp_.clear_nozzle_rotation(name)

    @override
    def measure_nozzle_xy(self, name: str, starting_position: Vec2, options):
        try:
            result = self.pnp_.measure_nozzle(
                starting_position=starting_position,
                light_sensitivity=options.light_sensitivity,
            )
        except DetectionError as err:
            return Err(measure_nozzle_xy_workflow.MeasureError(err.message, image=err.image, error=err))
        except PickAndPlaceError as err:
            return Err(measure_nozzle_xy_workflow.MeasureError(err.message, error=err))
        else:
            return Ok(
                measure_nozzle_xy_workflow.Measurement(
                    position=result.final_position,
                    image=result.annotated_image,
                )
            )

    @override
    def save_nozzle_xy_calibration(self, xy):
        self.pnp_.save_nozzle_xy_offset(xy.name, xy.offset)

    @override
    def save_nozzle_xyz_calibration(self, xyz):
        # NOTE: We're not currently saving the Z offset for the nozzle. This doesn't appear to be necessary for
        # dogfooding, but might be useful to do in the future.
        self.pnp_.save_nozzle_xy_offset(xyz.name, xyz.offset.xy)

    @override
    def create_nozzle_xy_calibration_robot(self, nozzle: str):
        return pnp_robots.PnPNozzleXYCalibrationRobot(self.pnp_, nozzle)

    @override
    def create_nozzle_xyz_calibration_robot(self, nozzle: str):
        return pnp_robots.PnPNozzleXYZCalibrationRobot(self.pnp_, nozzle)

    @override
    def must_calibrate_bottom_camera(self) -> bool:
        return True

    @override
    def move_calibration_nozzle_to_bottom_camera(self):
        robot = BottomCameraCalibrationRobot(pnp=self.pnp_, nozzle="left")
        robot.move(*robot.camera_position())

    @override
    def calibrate_bottom_camera(self, options) -> CameraCalibrationResult:
        detector = NozzleDetector(
            light_sensitivity=options.light_sensitivity,
        )
        robot = BottomCameraCalibrationRobot(pnp=self.pnp_, nozzle="left")
        calibrator = BottomCameraCalibrator(robot=robot, nozzle_detector=detector)

        try:
            calibrator.step_1_seek_nozzle_to_camera_center()
            calibrator.step_2_measure_camera_transform()
            calibrator.step_3_apply_results()
        except DetectionError as err:
            return Err(err)
        except PickAndPlaceError as err:
            return Err(err)
        else:
            return Ok(calibrator.calculated_calibration())

    @override
    def initialize_feeders(self):
        # NOTE: This is a separate method since it can take some time to complete.
        self.feeders_.initialize_feeders()

    @override
    def must_check_feeders(self):
        # NOTE: Currently this is always true, as a new instance of `PhotonFeeders` is created when starting Preflight.
        return not self.feeders_.is_ready

    @override
    def get_feeders(self):
        return {
            f.name: Feeder(
                name=f.name,
                present=f.is_present,
                position=f.pick_xyz,
                part=f.part_name,
                nozzle=f.nozzle or "left",
            )
            for f in self.feeders_.enabled_feeders
            # NOTE: This isn't technically needed, but type checkers can't figure out that part can not be None for
            # enabled feeders.
            if f.part_name is not None
        }

    @override
    def fallback_feeder_pick_location(self) -> Vec3:
        return Vec3(self.pnp_.settings.homing_fiducial_position, self.pnp_.settings.workplane_z + 5)

    @override
    def check_feeder_present(self, feeder: str) -> bool:
        photon_feeder = self.feeders_.feeders[feeder]
        photon_feeder.initialize()
        return photon_feeder.is_present

    @override
    def confirm_feeder(self, feeder: Feeder) -> None:
        photon_feeder = self.feeders_.feeders[feeder.name]

        # TODO: This should be persisted in the feeder configuration as well.
        photon_feeder.pick_xyz = feeder.position

    @override
    def create_nozzle_xyz_robot(self, nozzle: str):
        return pnp_robots.PnPNozzleXYZRobot(self.pnp_, nozzle=nozzle)

    @override
    def must_check_boards(self) -> bool:
        return bool(self.job_.enabled_boards_without_measured_pose)

    @override
    def get_boards(self) -> Mapping[str, Board]:
        boards = {}

        for b in self.job_.boards.values():
            fids = {}
            for f in b.enabled_fiducials.values():
                fid = measure_fiducial_workflow.Fiducial(
                    name=f.reference,
                    position=b.get_rough_fiducial_pose(f.reference).world_position,
                    options=measure_fiducial_workflow.MeasureOptions(
                        light_sensitivity=f.light_sensitivity,
                        diameter=f.diameter,
                    ),
                )
                fids[fid.name] = fid

            boards[b.name] = Board(
                name=b.name,
                rough_pose=b.rough_pose,
                fiducials=fids,
                measured_pose=b.measured_pose,
            )

        return boards

    @override
    def create_fiducial_xy_robot(self):
        return pnp_robots.PnPHeadXYRobot(self.pnp_)

    @override
    def measure_board_fiducial(self, starting_position, options):
        try:
            result = self.pnp_.seek_fiducial(
                expected_position=starting_position,
                diameter=options.diameter,
                light_sensitivity=options.light_sensitivity,
                margin=options.margin,
            )
        except DetectionError as err:
            err.image.timeline.save_chart("error.png")
            return Err(measure_fiducial_workflow.MeasureError(err.message, image=err.image, error=err))
        except PickAndPlaceError as err:
            return Err(measure_fiducial_workflow.MeasureError(err.message, error=err))
        else:
            return Ok(
                measure_fiducial_workflow.Measurement(
                    position=result.final_position,
                    image=result.annotated_image,
                )
            )

    @override
    def calculate_board_pose(self, board, fiducial_measurements):
        board_ = self.job_.boards[board.name]
        for name, position in fiducial_measurements.items():
            board_.add_fiducial_measurement(fiducial_name=name, world_position=position)

        pose = board_.calculate_pose()
        return pose

    @override
    def confirm_board(self, board: Board) -> None:
        pass

    @override
    def move_to_park(self) -> None:
        xy = self.pnp_.settings.homing_fiducial_position
        self.pnp_.move_xy(*xy, safe_z=True)

    @override
    def workplane_z(self) -> float:
        return self.pnp_.settings.workplane_z
