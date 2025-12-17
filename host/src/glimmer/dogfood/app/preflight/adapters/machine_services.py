# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec3
from glimmer.common.result import Err, Ok
from glimmer.dogfood.app.feeders.photon_feeders import PhotonFeeders
from glimmer.dogfood.app.preflight import (
    check_bottom_camera,
    check_feeders,
    check_fiducial,
    check_mechanical_home,
    check_primary_nozzle,
    check_secondary_nozzle,
    check_visual_home,
    preflight,
    review,
)
from glimmer.dogfood.app.preflight.common.measurement import MeasureError, ScalarMeasurement, XYMeasurement
from glimmer.pnp import PickAndPlace
from glimmer.pnp._pnp_robots import BottomCameraCalibrationRobot
from glimmer.pnp.calibration.bottom_camera_calibration import BottomCameraCalibrator
from glimmer.pnp.errors import DetectionError, PickAndPlaceError
from glimmer.pnp.vision.nozzle_detection import NozzleDetector


@dataclass(kw_only=True, slots=True, frozen=True)
class PreflightMachineServices(preflight.IMachineServices):
    pnp: PickAndPlace
    feeders: PhotonFeeders

    @override
    def for_check_mechanical_home(self):
        return CheckMechanicalHomeMachineService(pnp=self.pnp)

    @override
    def for_check_visual_home(self):
        return CheckVisualHomeMachineService(pnp=self.pnp)

    @override
    def for_check_primary_nozzle(self):
        return CheckPrimaryNozzleMachineService(pnp=self.pnp)

    @override
    def for_check_bottom_camera(self):
        return CheckBottomCameraMachineService(pnp=self.pnp)

    @override
    def for_check_secondary_nozzle(self):
        return CheckSecondaryNozzleMachineService(pnp=self.pnp)

    @override
    def for_check_feeders(self):
        return CheckFeedersMachineService(pnp=self.pnp, photon_feeders=self.feeders)

    @override
    def for_check_boards(self):
        return CheckFiducialMachineService(pnp=self.pnp)

    @override
    def for_review(self):
        return ReviewMachineService(pnp=self.pnp, feeders=self.feeders)


@dataclass(kw_only=True, slots=True, frozen=True)
class CheckMechanicalHomeMachineService(check_mechanical_home.IMachineService):
    pnp: PickAndPlace

    @override
    def is_mechanically_homed(self):
        return self.pnp.is_homed()

    @override
    def prepare_for_mechanical_home(self):
        self.pnp.disable_steppers()

    @override
    def mechanical_home(self):
        try:
            self.pnp.home()
        except PickAndPlaceError as err:
            return Err(err)
        else:
            return Ok(None)


@dataclass(kw_only=True, slots=True, frozen=True)
class CheckVisualHomeMachineService(check_visual_home.IMachineService):
    pnp: PickAndPlace

    @override
    def is_visually_homed(self):
        return self.pnp.is_xy_calibrated()

    @override
    def get_visual_home_position(self):
        return self.pnp.settings.homing_fiducial_position

    @override
    def measure_visual_home_position(self, starting_position, options):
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
                XYMeasurement(
                    result.final_position,
                    image=result.annotated_image,
                )
            )

    @override
    def confirm_visual_home_position(self, position):
        self.pnp.save_visual_home_position(position)

    @override
    def move_head_uncalibrated(self, position):
        self.pnp.move_xy_uncalibrated(*position)


@dataclass(kw_only=True, slots=True, frozen=True)
class CheckPrimaryNozzleMachineService(check_primary_nozzle.IMachineService):
    pnp: PickAndPlace
    nozzle: str = "left"

    @override
    def get_primary_nozzle_name(self) -> str:
        return self.nozzle

    @override
    def get_primary_nozzle_reference_position(self):
        xy = self.pnp.settings.homing_fiducial_position
        z = self.pnp.settings.workplane_z
        return Vec3(xy, z)

    @override
    def get_primary_nozzle_offset(self):
        xy = self.pnp.settings.nozzles[self.nozzle].offset
        # TODO: Is this correct? should it be workplane Z instead?
        z = 0
        return Vec3(xy, z)

    @override
    def confirm_primary_nozzle_offset(self, offset):
        # TODO: Set workplane Z from offset
        self.pnp.save_nozzle_xy_offset(self.nozzle, offset.xy)

    @override
    def clear_primary_nozzle_rotation(self):
        self.pnp.clear_nozzle_rotation(self.nozzle)

    @override
    def move_primary_nozzle_uncalibrated(self, position: Vec3):
        self.pnp.move_xy(*position.xy, safe_z=False)
        self.pnp.move_nozzle_z(self.nozzle, position.z)


@dataclass(kw_only=True, slots=True, frozen=True)
class CheckBottomCameraMachineService(check_bottom_camera.IMachineService):
    pnp: PickAndPlace
    nozzle: str = "left"

    @property
    def _settings(self):
        return self.pnp.settings.bottom_camera

    @override
    def get_bottom_camera_position(self):
        xy = self._settings.position
        z = self._settings.focal_plane_z
        return Vec3(xy, z)

    @override
    def confirm_bottom_camera_position(self, position):
        self._settings.position = position.xy
        # NOTE: Z is ignored

    @override
    def get_bottom_camera_pixels_per_mm(self):
        return self._settings.pixels_per_mm

    @override
    def confirm_bottom_camera_pixels_per_mm(self, pixels_per_mm: float):
        self._settings.pixels_per_mm = pixels_per_mm

    @override
    def measure_bottom_camera_position(self, starting_position, options):
        # HACK: TODO: I'm papering over BottomCameraCalibrator not being flexible enough to handle the new camera calibration
        # procedure, but this works ok for now.

        offset = self.pnp.settings.nozzles["left"].offset
        starting_position = starting_position - offset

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
                XYMeasurement(
                    result.final_position + offset,
                    image=result.annotated_image,
                )
            )

    @override
    def measure_bottom_camera_pixels_per_mm(self, starting_position, options):
        # HACK: TODO: Same as above, I'm papering over BottomCameraCalibrator's limits.

        detector = NozzleDetector(
            light_sensitivity=options.light_sensitivity,
        )
        robot = BottomCameraCalibrationRobot(pnp=self.pnp, nozzle="left")
        calibrator = BottomCameraCalibrator(robot=robot, nozzle_detector=detector)

        try:
            calibrator.step_1_seek_nozzle_to_camera_center()
            calibrator.step_2_measure_camera_transform()

        except DetectionError as err:
            return Err(MeasureError(err.message, image=err.image, error=err))
        except PickAndPlaceError as err:
            return Err(MeasureError(err.message, error=err))

        else:
            assert calibrator.result is not None
            return Ok(
                ScalarMeasurement(
                    calibrator.result.pose.pixels_per_mm,
                    image=calibrator.result.image,
                )
            )

    @override
    def move_bottom_camera_nozzle(self, position):
        self.pnp.move_nozzle_xy(self.nozzle, x=position.x, y=position.y, safe_z=True)
        self.pnp.move_nozzle_z(self.nozzle, z=position.z)


@dataclass(kw_only=True, slots=True, frozen=True)
class CheckSecondaryNozzleMachineService(check_secondary_nozzle.IMachineService):
    pnp: PickAndPlace
    nozzle: str = "right"

    @override
    def get_secondary_nozzle_name(self) -> str:
        return self.nozzle

    @override
    def get_secondary_nozzle_reference_position(self):
        xy = self.pnp.settings.bottom_camera.position
        z = self.pnp.settings.bottom_camera.focal_plane_z
        return Vec3(xy, z)

    @override
    def get_secondary_nozzle_offset(self):
        xy = self.pnp.settings.nozzles[self.nozzle].offset
        return Vec3(xy, 0)

    @override
    def confirm_secondary_nozzle_offset(self, offset):
        self.pnp.save_nozzle_xy_offset(self.nozzle, offset.xy)

    @override
    def clear_secondary_nozzle_rotation(self):
        self.pnp.clear_nozzle_rotation(self.nozzle)

    @override
    def move_secondary_nozzle_uncalibrated(self, position: Vec3):
        self.pnp.move_xy(*position.xy, safe_z=False)
        self.pnp.move_nozzle_z(self.nozzle, position.z)

    @override
    def measure_secondary_nozzle_position(self, starting_position, options):
        try:
            result = self.pnp.measure_nozzle(
                starting_position=starting_position.xy,
                light_sensitivity=options.light_sensitivity,
            )
        except DetectionError as err:
            return Err(MeasureError(err.message, image=err.image, error=err))
        except PickAndPlaceError as err:
            return Err(MeasureError(err.message, error=err))
        else:
            return Ok(
                XYMeasurement(
                    result.final_position,
                    image=result.annotated_image,
                )
            )


@dataclass(kw_only=True, frozen=True)
class CheckFeedersMachineService(check_feeders.IMachineService):
    pnp: PickAndPlace
    photon_feeders: PhotonFeeders

    @override
    def initialize_feeders(self):
        self.photon_feeders.initialize_feeders()
        present_feeders = tuple(feeder.name for feeder in self.photon_feeders.present_feeders)
        return present_feeders

    @override
    def get_default_pick_position(self):
        return Vec3(self.pnp.settings.homing_fiducial_position, self.pnp.settings.workplane_z + 5)

    @override
    def move_nozzle(self, nozzle, position):
        self.pnp.move_nozzle_xy(nozzle, x=position.x, y=position.y, safe_z=True)
        self.pnp.move_nozzle_z(nozzle, z=position.z)

    @override
    def check_feeder_presence(self, feeder):
        photon_feeder = self.photon_feeders.get_by_name(feeder)
        photon_feeder.initialize()
        return photon_feeder.is_present

    # TODO: Do we need a separate spot for saving the job feeder back to photon feeders?


@dataclass(kw_only=True, frozen=True)
class CheckFiducialMachineService(check_fiducial.IMachineService):
    pnp: PickAndPlace

    @override
    def measure_fiducial_position(self, starting_position, options):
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
                XYMeasurement(
                    result.final_position,
                    image=result.annotated_image,
                )
            )

    @override
    def move_head(self, position):
        self.pnp.move_xy(*position)


@dataclass
class ReviewMachineService(review.IMachineService):
    pnp: PickAndPlace
    feeders: PhotonFeeders

    @override
    def get_visual_home_position(self):
        return self.pnp.settings.homing_fiducial_position

    @override
    def get_bottom_camera_position(self):
        return Vec3(self.pnp.settings.bottom_camera.position, self.pnp.settings.bottom_camera.focal_plane_z)

    @override
    def get_bottom_camera_pixels_per_mm(self):
        return self.pnp.settings.bottom_camera.pixels_per_mm

    @override
    def get_workplane_z(self):
        return self.pnp.settings.workplane_z

    @override
    def get_primary_nozzle_offset(self):
        return Vec3(self.pnp.settings.nozzles["left"].offset, 0)

    @override
    def get_secondary_nozzle_offset(self):
        return Vec3(self.pnp.settings.nozzles["right"].offset, 0)

    @override
    def move_to_park(self):
        self.pnp.move_safe_z()
        self.pnp.move_xy(*self.pnp.settings.park_position)

    @override
    def move_head(self, position):
        self.pnp.move_xy(*position)

    @override
    def move_nozzle(self, nozzle, position) -> None:
        self.pnp.move_nozzle_xy(nozzle, *position.xy)
        self.pnp.move_nozzle_z(nozzle, position.z)
