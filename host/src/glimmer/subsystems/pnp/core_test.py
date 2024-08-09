# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common.math import BBox2D, Vec2D

from .core import apply_position_calibration


def test_apply_position_calibration():
    nominal_ref = Vec2D(100, 100)
    measured_ref = Vec2D(101, 99)
    limits = BBox2D(Vec2D(0, 0), Vec2D(200, 200))

    # Passing in the ref position should return the measured ref location
    result = apply_position_calibration(
        nominal_reference_location=nominal_ref,
        measured_reference_location=measured_ref,
        axes_limits=limits,
        location=Vec2D(100, 100),
    )
    assert result == Vec2D(101, 99)

    # Passing in something outside of the limits should clip into the coordinate space.
    result = apply_position_calibration(
        nominal_reference_location=nominal_ref,
        measured_reference_location=measured_ref,
        axes_limits=limits,
        location=Vec2D(-1, -1),
    )
    assert result == Vec2D(0, 0)

    # Passing in something *close* to the limits should clip but also still apply the offset.
    result = apply_position_calibration(
        nominal_reference_location=nominal_ref,
        measured_reference_location=measured_ref,
        axes_limits=limits,
        location=Vec2D(0, -1),
    )
    assert result == Vec2D(1, 0)
