# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Implementation of `IProvider` using `glimmer.pnp`."""

from dataclasses import dataclass, field
from typing import override

from loglady import Logger

from glimmer.common import logging
from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app.common.jogger import pnp_robots
from glimmer.dogfood.app.feeders.photon_feeders import PhotonFeeders
from glimmer.dogfood.framework import Err, Ok
from glimmer.pnp import PickAndPlace, PickAndPlaceError
from glimmer.pnp._pnp_robots import BottomCameraCalibrationRobot
from glimmer.pnp.calibration.bottom_camera_calibration import BottomCameraCalibrator
from glimmer.pnp.errors import DetectionError
from glimmer.pnp.vision.nozzle_detection import NozzleDetector

from .provider import IProvider

# TODO: Make this a separate type that lives in glimmer.dogfood.app.preflight.types.
from .steps.check_bottom_camera import CameraCalibrationResult
from .types import MeasureError, Measurement


@dataclass(kw_only=True, slots=True, frozen=True)
class Provider(IProvider):
    pnp: PickAndPlace = field(repr=False)
    feeders: PhotonFeeders = field(repr=False)

    log: Logger = field(default_factory=lambda: logging.bind(prefix="prefight-provider"), init=False, repr=False)

    #
    # Mechanical home
    #

    @override
    def must_mechanical_home(self) -> bool:
        return not self.pnp.is_homed()

    @override
    def prepare_for_mechanical_home(self) -> None:
        self.pnp.disable_steppers()

    @override
    def mechanical_home(self):
        try:
            self.pnp.home()
        except PickAndPlaceError as err:
            return Err(err)
        else:
            return Ok(None)

    #
    # Visual home
    #

    @override
    def must_visual_home(self) -> bool:
        return not self.pnp.is_xy_calibrated()

    @override
    def measure_visual_home(self, starting_position, options):
        try:
            result = self.pnp.measure_visual_home_fiducial(
                starting_position=starting_position,
                diameter=options.diameter,
                light_sensitivity=options.light_sensitivity,
                margin=options.margin,
            )
        except DetectionError as err:
            return Err(
                MeasureError(
                    err.message,
                    image=err.image.timeline.last_annotation(),
                    error=err,
                )
            )
        except PickAndPlaceError as err:
            return Err(MeasureError(err.message, error=err))
        else:
            return Ok(
                Measurement(
                    position=result.final_position,
                    image=result.annotated_image,
                )
            )

    @override
    def confirm_visual_home(self, xy):
        self.pnp.save_visual_home_position(xy)
        self.log.success("saved visual home position", xy=xy)

    @override
    def create_visual_home_robot(self):
        return pnp_robots.PnPHeadXYRobot(self.pnp, uncalibrated=True)

    #
    # Primary nozzle
    #

    @override
    def must_calibrate_primary_nozzle(self) -> bool:
        # TODO: Once we have "calibration stack", this should return True only when necessary
        return True

    @override
    def clear_nozzle_rotation(self, nozzle):
        # TODO: Maybe this should live in a robot?
        self.pnp.clear_nozzle_rotation(nozzle)

    @override
    def save_primary_nozzle_offset(self, nozzle, offset_xy):
        # NOTE: We're not currently saving the Z offset for the nozzle. This doesn't appear to be necessary for
        # dogfooding, but might be useful to do in the future.
        self.pnp.save_nozzle_xy_offset(nozzle, offset_xy)
        self.log.success("saved primary nozzle offset", nozzle=nozzle, offset_xy=offset_xy)

    @override
    def create_primary_nozzle_robot(self, nozzle):
        return pnp_robots.PnPNozzleXYZCalibrationRobot(self.pnp, nozzle)

    #
    # Secondary nozzle
    #

    @override
    def must_calibrate_secondary_nozzle(self) -> bool:
        # TODO: Once we have "calibration stack", this should return True only when necessary
        return False

    @override
    def measure_secondary_nozzle(self, nozzle, starting_position: Vec2, options):
        try:
            result = self.pnp.measure_nozzle(
                starting_position=starting_position,
                light_sensitivity=options.light_sensitivity,
            )
        except DetectionError as err:
            return Err(MeasureError(err.message, image=err.image, error=err))
        except PickAndPlaceError as err:
            return Err(MeasureError(err.message, error=err))
        else:
            return Ok(
                Measurement(
                    position=result.final_position,
                    image=result.annotated_image,
                )
            )

    @override
    def save_secondary_nozzle_offset(self, nozzle, offset_xy):
        self.pnp.save_nozzle_xy_offset(nozzle, offset_xy)
        self.log.success("saved secondary nozzle offset", nozzle=nozzle, offset_xy=offset_xy)

    @override
    def create_secondary_nozzle_robot(self, nozzle):
        return pnp_robots.PnPNozzleXYCalibrationRobot(self.pnp, nozzle)

    #
    # Bottom camera
    #

    @override
    def must_calibrate_bottom_camera(self) -> bool:
        # TODO:  Once we have "calibration stack", this should return True only if totally necessary
        return False

    @override
    def move_calibration_nozzle_to_bottom_camera(self):
        # TODO: Would it make more sense to return the bottom camera robot?
        robot = BottomCameraCalibrationRobot(pnp=self.pnp, nozzle="left")
        robot.move(*robot.camera_position())

    @override
    def calibrate_bottom_camera(self, options) -> CameraCalibrationResult:
        detector = NozzleDetector(
            light_sensitivity=options.light_sensitivity,
        )
        robot = BottomCameraCalibrationRobot(pnp=self.pnp, nozzle="left")
        calibrator = BottomCameraCalibrator(robot=robot, nozzle_detector=detector)

        try:
            calibrator.step_1_seek_nozzle_to_camera_center()
            calibrator.step_2_measure_camera_transform()
            calibrator.step_3_apply_results()
            self.log.success("calibrated bottom camera", result=calibrator.result)

        except DetectionError as err:
            return Err(err)
        except PickAndPlaceError as err:
            return Err(err)

        else:
            assert calibrator.result is not None
            return Ok(calibrator.result)

    #
    # Feeders
    #

    @override
    def initialize_feeders(self):
        self.feeders.initialize_feeders()
        present_feeders = tuple(feeder.name for feeder in self.feeders.present_feeders)
        return present_feeders

    @override
    def fallback_feeder_pick_xyz(self) -> Vec3:
        return Vec3(self.pnp.settings.homing_fiducial_position, self.pnp.settings.workplane_z + 5)

    @override
    def check_feeder_present(self, feeder: str) -> bool:
        photon_feeder = self.feeders.feeders[feeder]
        photon_feeder.initialize()
        return photon_feeder.is_present

    @override
    def save_feeder_pick_xyz(self, feeder: str, pick_xyz: Vec3):
        photon_feeder = self.feeders.feeders[feeder]
        # TODO: This should be persisted in the feeder configuration as well.
        photon_feeder.pick_xyz = pick_xyz
        self.log.success("saved feeder pick xyz", feeder=feeder, pick_xyz=pick_xyz)

    @override
    def create_feeder_pick_xyz_robot(self, nozzle: str):
        return pnp_robots.PnPNozzleXYZRobot(self.pnp, nozzle=nozzle)

    #
    # Boards
    #

    @override
    def measure_fiducial(self, starting_position, options):
        try:
            result = self.pnp.seek_fiducial(
                expected_position=starting_position,
                diameter=options.diameter,
                light_sensitivity=options.light_sensitivity,
                margin=options.margin,
            )
        except DetectionError as err:
            return Err(
                MeasureError(
                    err.message,
                    image=err.image.timeline.last_annotation(),
                    error=err,
                )
            )
        except PickAndPlaceError as err:
            return Err(MeasureError(err.message, error=err))
        else:
            return Ok(
                Measurement(
                    position=result.final_position,
                    image=result.annotated_image,
                )
            )

    @override
    def create_fiducial_xy_robot(self):
        return pnp_robots.PnPHeadXYRobot(self.pnp)

    #
    # Review
    #

    @override
    def move_to_park(self) -> None:
        xy = self.pnp.settings.homing_fiducial_position
        self.pnp.move_xy(*xy, safe_z=True)

    @override
    def workplane_z(self) -> float:
        return self.pnp.settings.workplane_z

    @override
    def move_nozzle_xyz(self, nozzle: str, xyz: Vec3):
        self.pnp.move_nozzle_xy(nozzle, xyz.x, xyz.y, safe_z=True)
        self.pnp.move_nozzle_z(nozzle, z=xyz.z)

    @override
    def move_head_xy(self, xy: Vec2):
        self.pnp.move_xy(*xy, safe_z=True)
