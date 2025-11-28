# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.dogfood.app.preflight.common.measurement import MeasureError, Measurement, MeasureResult
from glimmer.dogfood.framework import Result
from glimmer.vision.timeline import ImageOrSupportsToImage

__all__ = [
    "MeasureError",
    "MeasureOptions",
    "MeasurePixelsPerMMResult",
    "MeasureResult",
    "Measurement",
    "PixelsPerMMMeasurement",
]


@dataclass(kw_only=True, slots=True, frozen=True)
class MeasureOptions:
    light_sensitivity: float = 0.5
    diameter: float = 1


@dataclass(frozen=True, slots=True)
class PixelsPerMMMeasurement:
    pixels_per_mm: float
    image: ImageOrSupportsToImage | None = None


type MeasurePixelsPerMMResult = Result[PixelsPerMMMeasurement, MeasureError]
