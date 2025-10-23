# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

from glimmer.common.geometry import Angle, Vec2


@dataclass(kw_only=True, frozen=True, slots=True)
class PlacementInfo:
    # Basic info about a placement, used to review board location.
    name: str
    part_name: str | None
    position: Vec2
    rotation: Angle
