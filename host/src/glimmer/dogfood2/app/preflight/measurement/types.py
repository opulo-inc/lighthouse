# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.result import Result
from glimmer.vision.timeline import ImageOrSupportsToImage


@dataclass(frozen=True, slots=True)
class _BaseMeasurement[V]:
    value: V
    image: ImageOrSupportsToImage | None = None


@dataclass(frozen=True, slots=True)
class Error:
    message: str
    image: ImageOrSupportsToImage | None = None
    error: Exception | None = None


@dataclass(frozen=True, slots=True)
class ScalarMeasurement(_BaseMeasurement[float]):
    pass


type ScalarResult = Result[ScalarMeasurement, Error]


@dataclass(frozen=True, slots=True)
class XYMeasurement(_BaseMeasurement[Vec2]):
    pass


type XYResult = Result[XYMeasurement, Error]


@dataclass(frozen=True, slots=True)
class XYZMeasurement(_BaseMeasurement[Vec3]):
    pass


type XYZResult = Result[XYZMeasurement, Error]
