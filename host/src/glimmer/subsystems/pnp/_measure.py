# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal
from typing import Any, Protocol, override

import pydantic

from glimmer.common.math import Vec2D, Vec3D
from glimmer.common.result import Err, Ok, Result, is_err, is_ok

from ._move import MoveError, MoveResult

#
# TODO: These should maybe be defined over in the vision service, but it gets to hang out here for now.
#


class VisionResult(pydantic.BaseModel):
    is_valid: bool = True
    data: dict[str, Any] = pydantic.Field(default_factory=dict)


class VisionError(Exception):
    pass


#
# Types
#


class MoveFn(Protocol):
    def __call__(self, *, destination: Vec2D | Vec3D, safe_z: bool) -> MoveResult: ...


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
    def perform_measurement[MeasurementT: Measurement](
        self,
        *,
        fn: MeasureFn[MeasurementT],
        location: Vec3D | Vec2D,
        attempts: int = 1,
        move_fn: MoveFn | None = None,
    ) -> Result[MeasurementT, Errors]: ...

    def perform_vision(self, *, script: str) -> Result[VisionResult, VisionError]: ...


class MeasurerStub(IMeasurer):
    def __init__(self) -> None:
        super().__init__()
        self.perform_measurement_result: Callable[..., Result[Any, Errors]] = lambda *_, **__: Err(
            MeasurementError("stub not configured")
        )
        self.perform_vision_result: Callable[..., Result[VisionResult, VisionError]] = lambda *_, **__: Err(
            VisionError("stub not configured")
        )

    @override
    def perform_measurement[MeasurementT: Measurement](
        self,
        *,
        fn: MeasureFn[MeasurementT],
        location: Vec3D | Vec2D,
        attempts: int = 1,
        move_fn: MoveFn | None = None,
    ) -> Result[MeasurementT, Errors]:
        return self.perform_measurement_result(fn=fn, location=location, attempts=attempts, move_fn=move_fn)

    @override
    def perform_vision(self, *, script: str) -> Result[VisionResult, VisionError]:
        return self.perform_vision_result(script=script)


class Measurer(IMeasurer):
    actions: IMeasureActions

    def __init__(self, actions: IMeasureActions):
        super().__init__()
        self.actions = actions

    @override
    def perform_measurement[MeasurementT: Measurement](
        self,
        *,
        fn: MeasureFn[MeasurementT],
        location: Vec3D | Vec2D,
        attempts: int = 1,
        move_fn: MoveFn | None = None,
    ) -> Result[MeasurementT, Errors]:
        """
        Carries out a measurement at the provided location using the measure function.

        Handles moving to the initial location and then running the measurement function, and can also re-attempt
        the measurement if needed.
        """

        # TODO: Does it make sense to put the move function here? I suppose if this handles retries, then yes.
        if move_fn and is_err(err := move_fn(destination=location, safe_z=True)):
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

    @override
    def perform_vision(self, *, script: str) -> Result[VisionResult, VisionError]:
        return self.actions.run_vision_script(script=script)


#
# Fiducial measurement
#


def perform_fiducial_measurement(
    *, measurer: IMeasurer, fiducial_location: Vec2D, attempts: int = 1, move_fn: MoveFn | None = None
) -> Result[FiducialMeasurement, Errors]:
    """Measures a fiducial and returns its diameter and its center in workspace coordinates."""
    return measurer.perform_measurement(
        fn=_measure_fiducial, location=fiducial_location, attempts=attempts, move_fn=move_fn
    )


class FiducialMeasurement(Measurement):
    center: Vec2D
    diameter: Decimal


def _measure_fiducial(measurer: IMeasurer) -> Result[FiducialMeasurement, Errors]:
    if is_err(result := measurer.perform_vision(script="fiducial.py")):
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
