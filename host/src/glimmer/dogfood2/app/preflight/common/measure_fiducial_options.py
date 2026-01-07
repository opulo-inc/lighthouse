# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass


@dataclass(kw_only=True, slots=True, frozen=True)
class MeasureFiducialOptions:
    light_sensitivity: float = 0.5
    diameter: float = 1
    margin: float = 0.25
