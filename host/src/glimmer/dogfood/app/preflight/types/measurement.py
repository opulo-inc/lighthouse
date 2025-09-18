# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.common.geometry import Vec2
from glimmer.dogfood.framework import Result
from glimmer.vision.timeline import ImageOrSupportsToImage


@dataclass(frozen=True, slots=True)
class Measurement:
    position: Vec2
    image: ImageOrSupportsToImage | None = None


@dataclass(frozen=True, slots=True)
class MeasureError(Exception):
    message: str
    image: ImageOrSupportsToImage | None = None
    error: Exception | None = None


type MeasureResult = Result[Measurement, MeasureError]
