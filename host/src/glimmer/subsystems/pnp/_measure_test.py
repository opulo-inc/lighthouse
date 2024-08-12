# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading
from decimal import Decimal
from typing import Literal, override

import pytest

from glimmer.common.math import Vec2D, Vec3D
from glimmer.common.result import Err, Ok, Result, is_err, is_ok
from glimmer.subsystems.pnp._measure import VisionError
from glimmer.subsystems.pnp._move import MoveError

from ._measure import (
    IMeasureActions,
    Measurement,
    MeasurementError,
    VisionResult,
    perform_measure,
    perform_measure_fiducial,
)


class Actions(IMeasureActions):
    def __init__(self):
        super().__init__()
        self.allow_move = True
        self.moves = []
        self.vision_result: VisionResult | None = None

    @override
    def move_to(self, destination: Vec3D) -> Result[Literal[True], MoveError]:
        if self.allow_move:
            self.moves.append(("move_to_xy", destination))
            return Ok(value=True)
        return Err(MoveError("can't move to location"))

    @override
    def run_vision_script(self, script: str) -> Result[VisionResult, VisionError]:
        if self.vision_result:
            return Ok(self.vision_result)
        return Err(VisionError("vision unavailable"))


class SimpleMeasurement(Measurement):
    location: Vec2D


def test_perform_measure_success():
    actions = Actions()

    def success_measure_fn(actions):
        return Ok(SimpleMeasurement(location=Vec2D(1, 2)))

    result = perform_measure(
        actions=actions, measure_location=Vec3D(25, 50, 0), measure_fn=success_measure_fn, attempts=1
    )

    assert is_ok(result)
    assert result.unwrap().location == Vec2D(1, 2)

    assert actions.moves == [("move_to_xy", Vec3D(25, 50, 0))]


def test_perform_measure_err():
    actions = Actions()

    def err_measure_fn(actions):
        return Err(MeasurementError("nope"))

    result = perform_measure(actions=actions, measure_location=Vec3D(25, 50, 0), measure_fn=err_measure_fn, attempts=1)

    assert is_err(result)

    with pytest.raises(MeasurementError, match="nope"):
        result.unwrap()


def test_perform_measure_err_reattempt():
    actions = Actions()
    flag = threading.Event()

    def err_measure_fn(actions):
        if not flag.is_set():
            flag.set()
            return Err(MeasurementError("not yet"))
        return Ok(SimpleMeasurement(location=Vec2D(1, 2)))

    result = perform_measure(actions=actions, measure_location=Vec3D(25, 50, 0), measure_fn=err_measure_fn, attempts=2)

    assert is_ok(result)
    assert result.unwrap().location == Vec2D(1, 2)


def test_perform_measure_move_fatal_err():
    # Checks that an error with the initial call to actions.move_xy() will result in the measurement function never being called.

    actions = Actions()
    actions.allow_move = False
    counter = [0]

    def err_measure_fn(actions):
        counter[0] += 1
        return Err(MeasurementError("yikes!"))

    result = perform_measure(actions=actions, measure_location=Vec3D(25, 50, 0), measure_fn=err_measure_fn, attempts=3)

    assert is_err(result)

    with pytest.raises(MoveError, match="move"):
        result.unwrap()

    assert counter[0] == 0


def test_perform_measure_inner_fatal_err():
    # Checks that any MoveError returned by the measurement function itself will return immediately and not retry.

    actions = Actions()
    counter = [0]

    def err_measure_fn(actions):
        counter[0] += 1
        return Err(MoveError("yikes!"))

    result = perform_measure(actions=actions, measure_location=Vec3D(25, 50, 0), measure_fn=err_measure_fn, attempts=3)

    assert is_err(result)

    with pytest.raises(MoveError, match="yikes!"):
        result.unwrap()

    assert counter[0] == 1


def test_perform_measure_fiducial():
    # TODO: This is pretty simplistic right now!!

    actions = Actions()
    actions.vision_result = VisionResult(
        is_valid=True,
        data=dict(
            center=["10", "12"],
            diameter="42",
        ),
    )

    result = perform_measure_fiducial(actions=actions, fiducial_location=Vec3D(25, 50, 0), attempts=3)

    assert is_ok(result)

    measurement = result.unwrap()

    assert measurement.center == Vec2D("10", "12")
    assert measurement.diameter == Decimal("42")
