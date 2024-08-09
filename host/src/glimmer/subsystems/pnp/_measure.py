# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from dataclasses import dataclass
from decimal import Decimal
from typing import Any, Protocol

import pydantic

from glimmer.common.math import Vec2D

#
# Global types that need to be defined at the top of the file.
#


class MeasureResult(pydantic.BaseModel):
    """Base class for all measurement results"""


#
# Specialized measurement generators
#


def generate_measure_fiducial(fiducial_location: Vec2D, attempts: int) -> GenerateMeasureReturn[FiducialMeasureResult]:
    yield from generate_measure_generic(fiducial_location, attempts=attempts, measure_fn=_fiducial_measure_fn)


class FiducialMeasureResult(MeasureResult):
    center: Vec2D
    diameter: Decimal


def _fiducial_measure_fn(attempt: int, last_result: VisionResult | None):
    result: VisionResult = yield RunVisionScript(script="fiducial.py")
    if result.is_valid:
        center: tuple[str, str] = result.data["center"]
        diameter: str = result.data["diameter"]
        return FiducialMeasureResult(
            center=Vec2D(*center),
            diameter=Decimal(diameter),
        )
    return result


#
# Generic measurement generator
#


def generate_measure_generic[ResultT: MeasureResult](
    measure_location: Vec2D, measure_fn: MeasureFn[ResultT], attempts: int
) -> GenerateMeasureReturn[ResultT]:
    yield MoveToSafeZ()
    yield MoveToXY(measure_location)

    last_result = None
    for n in range(attempts):
        last_result = yield from measure_fn(attempt=n, last_result=last_result)

        if isinstance(last_result, MeasureResult):
            yield last_result
            return

    msg = f"Couldn't obtain valid measurement after {attempts} attempts"
    yield MeasureError(msg)


type GenerateMeasureReturn[ResultT: MeasureResult] = Generator[Actions | MeasureError | ResultT, VisionResult, None]


class MeasureFn[Result: MeasureResult](Protocol):
    def __call__(
        self, *, attempt: int, last_result: VisionResult | None
    ) -> Generator[
        Actions | MeasureError,
        VisionResult,
        VisionResult | Result,
    ]: ...


#
# Errors that can be yielded/raised from generate_
#


class MeasureError(Exception):
    pass


#
# Actions that can be yielded from generate_*
#


@dataclass
class MoveToSafeZ:
    pass


@dataclass
class MoveToXY:
    destination: Vec2D


@dataclass
class RunVisionScript:
    script: str


type Actions = MoveToSafeZ | MoveToXY | RunVisionScript


# TODO: This should likely be defined over in the vision service, but it gets to hang out here for now.
class VisionResult(pydantic.BaseModel):
    is_valid: bool
    data: dict[str, Any]
