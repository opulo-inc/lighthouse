# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from decimal import Decimal

import pytest

from glimmer.common.math import Vec2D

from ._measure import ActionRunVisionScript, MeasureResult, VisionResult, generate_measure
from ._move import (
    ActionMoveTo,
    MotionParams,
)


def test_generate_measure():
    params = MotionParams()
    params.state.is_homed = True
    params.state.measured_homing_fiducial_location = params.config.homing_fiducial_location

    gen = generate_measure(Vec2D(25, 25), attempts=3, motion_params=params)

    # First action should be moving to safe Z
    action = next(gen)
    assert isinstance(action, ActionMoveTo)
    assert action.axes == dict(z=params.config.safe_z)

    # Second should be moving to the measurement location
    action = next(gen)
    assert isinstance(action, ActionMoveTo)
    assert action.axes == dict(x=Decimal(25), y=Decimal(25), z=params.config.safe_z)

    # Third should request a vision script run
    action = next(gen)
    assert isinstance(action, ActionRunVisionScript)
    assert action.script == "TODO"

    # Next we send the vision result and should a measure result back
    vision_result = VisionResult(is_valid=True)
    result = gen.send(vision_result)
    assert isinstance(result, MeasureResult)

    # That should be the last thing, so the generator should exit.
    with pytest.raises(StopIteration):
        _ = next(gen)
