# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common.math import BBox2D, Vec2D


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
