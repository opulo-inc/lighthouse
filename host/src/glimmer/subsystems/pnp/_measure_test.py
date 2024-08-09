# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from decimal import Decimal

import pytest

from glimmer.common.math import Vec2D

from ._measure import (
    FiducialMeasureResult,
    MeasureResult,
    MoveToSafeZ,
    MoveToXY,
    RunVisionScript,
    VisionResult,
    generate_measure_fiducial,
    generate_measure_generic,
)


def test_generate_measure_generic():
    def test_measure_fn(attempt, last_result):
        result = yield RunVisionScript("test.py")
        if result.is_valid:
            return MeasureResult()
        else:
            return result

    gen = generate_measure_generic(Vec2D(25, 25), attempts=3, measure_fn=test_measure_fn)

    # First action should be moving to safe Z
    action = next(gen)
    assert isinstance(action, MoveToSafeZ)

    # Second should be moving to the measurement location
    action = next(gen)
    assert isinstance(action, MoveToXY)
    assert action.destination == Vec2D(25, 25)

    # Third should request a vision script run
    action = next(gen)
    assert isinstance(action, RunVisionScript)
    assert action.script == "test.py"

    # Next we send the vision result and should a measure result back
    vision_result = VisionResult(is_valid=True, data={})
    result = gen.send(vision_result)
    assert isinstance(result, MeasureResult)

    # That should be the last thing, so the generator should exit.
    with pytest.raises(StopIteration):
        _ = next(gen)


def test_generate_measure_fiducial():
    # TODO: This is pretty simplistic right now, just checking that it tries to execute the correct
    # script and translates the results correctly.

    gen = generate_measure_fiducial(Vec2D(25, 25), 3)

    for action in gen:
        if isinstance(action, RunVisionScript):
            assert action.script == "fiducial.py"
            result = gen.send(
                VisionResult(
                    is_valid=True,
                    data=dict(center=["10", "10"], diameter=1),
                ),
            )
            break
    else:
        assert False, "did not try to run the fiducial.py script"  # noqa: B011, PT015

    assert isinstance(result, FiducialMeasureResult)
    assert result.center == Vec2D(10, 10)
    assert result.diameter == Decimal(1)
