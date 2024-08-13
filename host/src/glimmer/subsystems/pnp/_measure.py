# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from decimal import Decimal
from typing import Any, Protocol, override

import pydantic

from glimmer.common.math import Vec2D, Vec3D
from glimmer.common.result import Err, Ok, Result, is_err, is_ok

from ._move import IMover, MoveError

#
# TODO: These should maybe be defined over in the vision service, but it gets to hang out here for now.
#


class VisionResult(pydantic.BaseModel):
    is_valid: bool
    data: dict[str, Any]


class VisionError(Exception):
    pass


#
# Types
#


class MeasureFn[MeasurementT: Measurement](Protocol):
    """A function that uses `actions` to perform measurements"""

    def __call__(self, *, measurer: IMeasurer) -> Result[MeasurementT, Errors]: ...


class Measurement(pydantic.BaseModel):
    """Base class for all measurements"""


class MeasurementError(Exception):
    """Base class for errors related to measurement"""


# All possible errors that can be returned by methods in this module
type Errors = MeasurementError | MoveError | VisionError


class IMeasureActions(Protocol):
    def run_vision_script(self, script: str) -> Result[VisionResult, VisionError]: ...


class IMeasurer(Protocol):
    actions: IMeasureActions
    mover: IMover

    def perform_measurement[MeasurementT: Measurement](
        self, *, fn: MeasureFn[MeasurementT], location: Vec3D | Vec2D, attempts: int = 1
    ) -> Result[MeasurementT, Errors]: ...


class Measurer(IMeasurer):
    actions: IMeasureActions
    mover: IMover

    def __init__(self, actions: IMeasureActions, mover: IMover):
        super().__init__()
        self.actions = actions
        self.mover = mover

    @override
    def perform_measurement[MeasurementT: Measurement](
        self, *, fn: MeasureFn[MeasurementT], location: Vec3D | Vec2D, attempts: int = 1
    ) -> Result[MeasurementT, Errors]:
        """
        Carries out a measurement at the provided location using the measure function.

        Handles moving to the initial location and then running the measurement function, and can also re-attempt
        the measurement if needed.
        """
        if is_err(err := self.mover.perform_move(destination=location, safe_z=True)):
            return err

        result = None

        # TODO: Does it make sense to do the retry logic here? Should that live elsewhere?

        for _ in range(attempts):
            result = fn(measurer=self)

            if is_ok(result) or isinstance(result.unwrap_err(), MoveError):
                return result

        if result is None:
            return Err(MeasurementError(f"Couldn't obtain valid measurement after {attempts} attempts"))

        return result


#
# Fiducial measurement
#


def perform_fiducial_measurement(
    measurer: IMeasurer, fiducial_location: Vec2D, attempts: int
) -> Result[FiducialMeasurement, Errors]:
    """Measures a fiducial and returns its diameter and its center in workspace coordinates."""
    return measurer.perform_measurement(fn=_measure_fiducial, location=fiducial_location, attempts=attempts)


class FiducialMeasurement(Measurement):
    center: Vec2D
    diameter: Decimal


def _measure_fiducial(measurer: IMeasurer) -> Result[FiducialMeasurement, Errors]:
    if is_err(result := measurer.actions.run_vision_script(script="fiducial.py")):
        return result

    data = result.unwrap().data

    center: tuple[str, str] = data["center"]
    diameter: str = data["diameter"]

    return Ok(
        FiducialMeasurement(
            center=Vec2D(*center),
            diameter=Decimal(diameter),
        )
    )
