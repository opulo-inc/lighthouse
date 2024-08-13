# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Any

from glimmer.common.result import Ok, Result, is_err

from ._measure import IMeasurer, perform_fiducial_measurement
from ._move import IMover


class Calibrator:
    def __init__(self, mover: IMover, measurer: IMeasurer):
        super().__init__()
        self.mover = mover
        self.measurer = measurer

    def perform_xy_calibration(self) -> Result[Any, Any]:
        if is_err(err := self.mover.perform_home_if_needed()):
            return err

        ref_location = self.mover.config.homing_fiducial_location

        err = self.mover.perform_uncalibrated_move(
            destination=ref_location,
        )

        if is_err(err):
            return err

        result = perform_fiducial_measurement(self.measurer, ref_location, attempts=3)
        if is_err(result):
            return result

        measurement = result.unwrap()

        # TODO: finish logic
        # move to adjusted fiducial location
        # measure again, check tolerance

        # TODO: Should this just set the overall offset?
        self.mover.state.measured_homing_fiducial_location = measurement.center

        return Ok()

    def perform_nozzle_calibration(self):
        pass
