# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from decimal import Decimal

import pydantic

from glimmer.common.math import BBox2D, Vec2D, Vec3D


def apply_position_calibration(
    *,
    nominal_reference_location: Vec2D,
    measured_reference_location: Vec2D,
    axes_limits: BBox2D,
    location: Vec2D,
) -> Vec2D:
    offset = measured_reference_location - nominal_reference_location
    adjusted = location + offset
    bound = axes_limits.constrain_point(adjusted)
    return bound


class MotionParameters(pydantic.BaseModel):
    max_x: Vec2D
    max_y: Vec2D
    max_z: Vec2D
    safe_z: Vec2D

    velocity: Decimal
    acceleration: Decimal

    park_location: Vec3D
    homing_fiducial_location: Vec2D


class CalibrationParameters(pydantic.BaseModel):
    measured_homing_fiducial_location: Vec2D | None = None
