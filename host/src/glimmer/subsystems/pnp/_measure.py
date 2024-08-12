# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from decimal import Decimal
from typing import Any, Literal, Protocol

import pydantic

from glimmer.common.math import Vec2D, Vec3D
from glimmer.common.result import Err, Ok, Result, is_err, is_ok
from glimmer.subsystems.pnp._move import MoveError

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

    def __call__(self, *, actions: IMeasureActions) -> Result[MeasurementT, Errors]: ...


class Measurement(pydantic.BaseModel):
    """Base class for all measurements"""


class MeasurementError(Exception):
    """Base class for errors related to measurement"""


# All possible errors that can be returned by methods in this module
type Errors = MeasurementError | MoveError | VisionError


class IMeasureActions(Protocol):
    def move_to(self, destination: Vec3D) -> Result[Literal[True], MoveError]: ...
    def run_vision_script(self, script: str) -> Result[VisionResult, VisionError]: ...


def perform_measure[MeasurementT: Measurement](
    *, actions: IMeasureActions, measure_location: Vec3D, measure_fn: MeasureFn[MeasurementT], attempts: int
) -> Result[MeasurementT, Errors]:
    """
    Carries out a measurement at the provided location using the measure function.

    Handles moving to the initial location and then running the measurement function, and can also re-attempt
    the measurement if needed.
    """
    if is_err(err := actions.move_to(measure_location)):
        return err

    result = None

    # TODO: Does it make sense to even do the retry logic here? Should that live elsewhere?

    for _ in range(attempts):
        result = measure_fn(actions=actions)

        if is_ok(result) or isinstance(result.unwrap_err(), MoveError):
            return result

    if result is None:
        return Err(MeasurementError(f"Couldn't obtain valid measurement after {attempts} attempts"))

    return result


#
# Fiducial measurement
#


def perform_measure_fiducial(
    actions: IMeasureActions, fiducial_location: Vec3D, attempts: int
) -> Result[FiducialMeasurement, Errors]:
    """Measures a fiducial and returns its diameter and its center in workspace coordinates."""
    return perform_measure(
        actions=actions, measure_location=fiducial_location, attempts=attempts, measure_fn=_measure_fiducial
    )


class FiducialMeasurement(Measurement):
    center: Vec2D
    diameter: Decimal


def _measure_fiducial(actions: IMeasureActions) -> Result[FiducialMeasurement, Errors]:
    if is_err(result := actions.run_vision_script(script="fiducial.py")):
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
