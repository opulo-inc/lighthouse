# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.result import Err, Ok, Result
from glimmer.vision.timeline import ImageOrSupportsToImage


@dataclass(frozen=True, slots=True)
class Measurement[V]:
    value: V
    image: ImageOrSupportsToImage | None = None


@dataclass(frozen=True, slots=True)
class MeasureError:
    message: str
    image: ImageOrSupportsToImage | None = None
    error: Exception | None = None


type MeasureResult[V] = Result[Measurement[V], MeasureError]


@dataclass(frozen=True, slots=True)
class ScalarMeasurement(Measurement[float]):
    pass


type ScalarMeasureResult = Result[ScalarMeasurement, MeasureError]


@dataclass(frozen=True, slots=True)
class XYMeasurement(Measurement[Vec2]):
    pass


type XYMeasureResult = Result[XYMeasurement, MeasureError]


@dataclass(frozen=True, slots=True)
class XYZMeasurement(Measurement[Vec3]):
    pass


type XYZMeasureResult = Result[XYZMeasurement, MeasureError]
