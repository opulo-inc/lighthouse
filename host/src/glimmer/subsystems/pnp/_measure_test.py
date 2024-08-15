# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading
from decimal import Decimal
from typing import override

import pytest

from glimmer.common.math import Vec2D, Vec3D
from glimmer.common.result import Err, Ok, Result, is_err, is_ok

from ._measure import (
    IMeasureActions,
    Measurement,
    MeasurementError,
    Measurer,
    VisionError,
    VisionResult,
    perform_fiducial_measurement,
)
from ._move import MoveError, MoverStub


class ActionsStub(IMeasureActions):
    def __init__(self):
        super().__init__()
        self.vision_result: VisionResult | None = None

    @override
    def run_vision_script(self, script: str) -> Result[VisionResult, VisionError]:
        if self.vision_result:
            return Ok(self.vision_result)
        return Err(VisionError("vision unavailable"))


class SimpleMeasurement(Measurement):
    location: Vec2D


def test_perform_measure_success():
    mover = MoverStub()
    actions = ActionsStub()
    measurer = Measurer(actions)

    def success_measure_fn(measurer):
        return Ok(SimpleMeasurement(location=Vec2D(1, 2)))

    result = measurer.perform_measurement(fn=success_measure_fn, location=Vec3D(25, 50, 0), move_fn=mover.perform_move)

    assert is_ok(result)
    assert result.unwrap().location == Vec2D(1, 2)

    assert mover.calls == [("perform_move", Vec3D(25, 50, 0), True)]


def test_perform_measure_err():
    mover = MoverStub()
    actions = ActionsStub()
    measurer = Measurer(actions)

    def err_measure_fn(measurer):
        return Err(MeasurementError("nope"))

    result = measurer.perform_measurement(fn=err_measure_fn, location=Vec3D(25, 50, 0), move_fn=mover.perform_move)

    assert is_err(result)

    with pytest.raises(MeasurementError, match="nope"):
        result.unwrap()


def test_perform_measure_err_reattempt():
    mover = MoverStub()
    actions = ActionsStub()
    measurer = Measurer(actions)
    flag = threading.Event()

    def err_measure_fn(measurer):
        if not flag.is_set():
            flag.set()
            return Err(MeasurementError("not yet"))
        return Ok(SimpleMeasurement(location=Vec2D(1, 2)))

    result = measurer.perform_measurement(
        fn=err_measure_fn, location=Vec3D(25, 50, 0), attempts=2, move_fn=mover.perform_move
    )

    assert is_ok(result)
    assert result.unwrap().location == Vec2D(1, 2)


def test_perform_measure_move_fatal_err():
    # Checks that an error with the initial call to mover.perform_move() will result in the measurement function never being called.

    mover = MoverStub()
    actions = ActionsStub()
    measurer = Measurer(actions)

    mover.perform_move_result = lambda _: Err(MoveError("oops"))
    counter = [0]

    def err_measure_fn(measurer):
        counter[0] += 1
        return Err(MeasurementError("yikes!"))

    result = measurer.perform_measurement(
        fn=err_measure_fn, location=Vec3D(25, 50, 0), attempts=2, move_fn=mover.perform_move
    )

    assert is_err(result)

    with pytest.raises(MoveError, match="oops"):
        result.unwrap()

    assert counter[0] == 0


def test_perform_measure_inner_fatal_err():
    # Checks that any MoveError returned by the measurement function itself will return immediately and not retry.

    mover = MoverStub()
    actions = ActionsStub()
    measurer = Measurer(actions)

    counter = [0]

    def err_measure_fn(measurer):
        counter[0] += 1
        return Err(MoveError("yikes!"))

    result = measurer.perform_measurement(
        fn=err_measure_fn, location=Vec3D(25, 50, 0), attempts=3, move_fn=mover.perform_move
    )

    assert is_err(result)

    with pytest.raises(MoveError, match="yikes!"):
        result.unwrap()

    assert counter[0] == 1


def test_perform_measure_fiducial():
    # TODO: This is pretty simplistic right now!!
    actions = ActionsStub()
    actions.vision_result = VisionResult(
        is_valid=True,
        data=dict(
            center=["10", "12"],
            diameter="42",
        ),
    )

    mover = MoverStub()
    measurer = Measurer(actions)

    result = perform_fiducial_measurement(
        measurer=measurer, fiducial_location=Vec2D(25, 50), attempts=3, move_fn=mover.perform_move
    )

    assert is_ok(result)

    measurement = result.unwrap()

    assert measurement.center == Vec2D("10", "12")
    assert measurement.diameter == Decimal("42")
