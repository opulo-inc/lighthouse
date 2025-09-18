# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

import pytest

from glimmer.common.canvas2d import IImageBitmap, SupportsToImage
from glimmer.common.geometry import Vec2
from glimmer.dogfood.app.common.jogger import IRobot
from glimmer.dogfood.app.preflight.types import (
    Fiducial,
    MeasureError,
    MeasureFiducialOptions,
    Measurement,
    MeasureResult,
)
from glimmer.dogfood.framework import Err, Ok, Result, is_err, is_ok

from .measure_fiducial_workflow import (
    IProvider,
    MeasureFiducialWorkflow,
)


@dataclass
class SupportsToImageStub(SupportsToImage):
    @override
    def to_image(self) -> IImageBitmap:
        raise NotImplementedError


@dataclass
class RobotStub(IRobot[Vec2]):
    xy: Vec2 = field(default_factory=Vec2.zero)

    @override
    def position(self) -> Vec2:
        return self.xy

    @override
    def move(self, position: Vec2):
        self.xy = position

    @override
    def move_safe_z(self):
        raise NotImplementedError


@dataclass
class ProviderStub(IProvider):
    robot: RobotStub

    starting_position: Vec2 | None = None
    measurement_options: MeasureFiducialOptions | None = None
    measurement_result: MeasureResult = field(
        default_factory=lambda: Ok(
            Measurement(
                position=Vec2.zero(),
                image=SupportsToImageStub(),
            )
        )
    )

    @override
    def measure_fiducial(self, starting_position: Vec2, options: MeasureFiducialOptions) -> MeasureResult:
        self.starting_position = starting_position
        self.measurement_options = options

        match self.measurement_result:
            case Ok(result):
                self.robot.xy = result.position
            case _:
                pass

        return self.measurement_result


@dataclass
class Helper:
    robot: RobotStub = field(default_factory=RobotStub)
    provider: ProviderStub = field(init=False)
    flow: MeasureFiducialWorkflow = field(init=False)

    def __post_init__(self):
        self.provider = ProviderStub(robot=self.robot)
        self.flow = MeasureFiducialWorkflow(
            provider=self.provider,
            robot=self.robot,
            initial=Fiducial(
                name="fid1",
                board_name="board1",
                position=Vec2(10, 20),
                board_position=Vec2.zero(),
            ),
        )

    def set_next_measurement_result(self, position: Vec2) -> Result[Measurement]:
        result = Ok(Measurement(position=position, image=SupportsToImageStub()))
        self.provider.measurement_result = result
        return result

    def set_next_measurement_error(self, error: Exception | str | None = None) -> Result[Measurement]:
        error = error if isinstance(error, Exception) else RuntimeError(error)
        result = Err(MeasureError(message=str(error), error=error))
        self.provider.measurement_result = result
        return result


@pytest.fixture
def helper() -> Helper:
    return Helper()


@pytest.fixture
def flow(helper: Helper) -> MeasureFiducialWorkflow:
    return helper.flow


def test_start_and_initial_measurement(helper: Helper, flow: MeasureFiducialWorkflow):
    helper.set_next_measurement_result(Vec2(15, 25))

    flow.prepare()
    assert flow.state == "pending"

    flow.measure()
    assert flow.state == "measured"

    result = flow.result
    assert is_ok(result)
    assert result.value.position == (15, 25)
    assert result.value.image is not None

    assert flow.pending.name == "fid1"
    assert flow.pending.position == (15, 25)

    assert flow.jogger.position == (15, 25)
    assert flow.jogger.was_moved is False


def test_start_and_fail_measurement(helper: Helper, flow: MeasureFiducialWorkflow):
    helper.set_next_measurement_error("oh no")

    flow.prepare()
    flow.measure()

    assert flow.state == "pending"

    result = flow.result
    assert is_err(result)
    assert "oh no" in result.error.message

    assert flow.pending.position == (10, 20)

    assert flow.jogger.position == (10, 20)
    assert flow.jogger.was_moved is False


def test_measure_and_confirm(helper: Helper, flow: MeasureFiducialWorkflow):
    helper.set_next_measurement_result(Vec2(15, 25))

    flow.prepare()
    flow.measure()

    assert flow.state == "measured"

    flow.confirm()
    assert flow.state == "confirmed"

    confirmed = flow.confirmed
    assert confirmed is not None
    assert confirmed.name == "fid1"
    assert confirmed.position == (15, 25)
    assert confirmed.options is not None


def test_adjust_position_and_confirm(helper: Helper, flow: MeasureFiducialWorkflow):
    helper.set_next_measurement_result(Vec2(15, 25))

    flow.prepare()
    flow.measure()

    assert flow.state == "measured"

    flow.adjust_position(Vec2(20, 30))
    assert flow.state == "pending"
    assert flow.pending.options == flow.initial.options, "options should stay the same"

    flow.confirm()
    assert flow.state == "confirmed"

    confirmed = flow.confirmed
    assert confirmed is not None
    assert confirmed.name == "fid1"
    assert confirmed.position == (20, 30)
    assert confirmed.options is not None


def test_adjust_position_and_measure(helper: Helper, flow: MeasureFiducialWorkflow):
    helper.set_next_measurement_result(Vec2(15, 25))

    flow.prepare()
    flow.measure()
    assert flow.state == "measured"

    flow.adjust_position(Vec2(20, 30))
    assert flow.state == "pending"
    assert flow.pending.options == flow.initial.options, "options should stay the same"

    assert flow.jogger.was_moved is True
    assert flow.jogger.position == (20, 30)

    # Running measure again should clear the jogging state and return to the confirm prompt.
    flow.measure()
    assert flow.state == "measured"

    assert flow.pending.position == (15, 25)

    assert flow.jogger.was_moved is False
    assert flow.jogger.position == (15, 25)


def test_fail_adjust_position_and_measure(helper: Helper, flow: MeasureFiducialWorkflow):
    helper.set_next_measurement_error("oh no")

    flow.prepare()
    flow.measure()

    assert flow.state == "pending"
    assert is_err(flow.result)
    assert flow.pending.position == (10, 20)
    assert flow.jogger.position == (10, 20)
    assert flow.jogger.was_moved is False

    # adjusting the position should keep it in pending state, just with a new position.
    flow.adjust_position(Vec2(20, 30))
    assert flow.state == "pending"
    assert is_err(flow.result)
    assert flow.pending.position == (20, 30)
    assert flow.jogger.position == (20, 30)
    assert flow.jogger.was_moved is True

    # retrying the measurement should return us to pending because it failed, but it should keep the position we set
    # before calling measure() again.
    helper.set_next_measurement_error("oh no 2")
    flow.measure()
    assert is_err(flow.result)
    assert "oh no 2" in flow.result.error.message
    assert flow.pending is not None
    assert flow.pending.position == (20, 30)
    assert flow.jogger is not None
    assert flow.jogger.position == (20, 30)
    assert flow.jogger.was_moved is False
