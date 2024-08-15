# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol, override

from glimmer.common.math import Vec2D
from glimmer.common.result import Ok, Result, is_err

from ._measure import IMeasurer, MeasurementError, VisionError, perform_fiducial_measurement
from ._move import IMover, MoveError


class ICalibrator(Protocol):
    def perform_xy_calibration(
        self, homing_fiducial_location: Vec2D
    ) -> Result[Vec2D, MeasurementError | MoveError | VisionError]: ...
    def perform_nozzle_calibration(self): ...


class Calibrator(ICalibrator):
    def __init__(self, mover: IMover, measurer: IMeasurer):
        super().__init__()
        self.mover = mover
        self.measurer = measurer

    @override
    def perform_xy_calibration(self, homing_fiducial_location: Vec2D):
        err = self.mover.perform_uncalibrated_move(
            destination=homing_fiducial_location,
        )

        if is_err(err):
            return err

        result = perform_fiducial_measurement(
            measurer=self.measurer,
            fiducial_location=homing_fiducial_location,
            attempts=3,
            move_fn=self.mover.perform_uncalibrated_move,
        )

        if is_err(result):
            return result

        measurement = result.unwrap()

        # TODO: finish logic
        # move to adjusted fiducial location
        # measure again, check tolerance

        offset = measurement.center - homing_fiducial_location
        self.mover.state.xy_offset = offset

        return Ok(offset)

    @override
    def perform_nozzle_calibration(self): ...
