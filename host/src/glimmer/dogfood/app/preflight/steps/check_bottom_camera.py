# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Protocol

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.result import Err, Ok, Result, is_ok
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.preflight.steps.measure_nozzle_xy_workflow import (
    MeasureNozzleXYOptions as NozzleMeasureOptions,
)
from glimmer.pnp.calibration.bottom_camera_calibration import CameraCalibrationResult as CameraCalibration

# TODO: Narrow the exception types here.
type CameraCalibrationResult = Result[CameraCalibration, Exception]


class IProvider(Protocol):
    def move_calibration_nozzle_to_bottom_camera(self): ...
    def calibrate_bottom_camera(self, options: NozzleMeasureOptions) -> CameraCalibrationResult: ...


class State(StateEnum):
    INITIAL = enum.auto()
    CALIBRATING = enum.auto()
    CALIBRATED = enum.auto()
    ERRORED = enum.auto()
    CONFIRMED = enum.auto()
    SKIPPED = enum.auto()


@dataclass(slots=True, kw_only=True)
class CheckBottomCamera(ChangeNotifier):
    IProvider = IProvider
    State = State

    provider: IProvider = field(repr=False)
    required: bool = field(default=True, repr=False)

    options: NozzleMeasureOptions = field(default_factory=NozzleMeasureOptions, init=False, repr=False)
    result: CameraCalibrationResult | None = field(default=None, init=False, repr=False)
    state: State = field(init=False, default=State.INITIAL)

    @property
    def skipped(self) -> bool:
        return self.state == State.SKIPPED

    @property
    def completed(self) -> bool:
        return self.state in (State.CONFIRMED, State.SKIPPED)

    @property
    def calibrated(self) -> bool:
        return is_ok(self.result)

    @property
    def confirmed(self) -> bool:
        return self.state == State.CONFIRMED

    @notify_listeners
    def skip(self):
        self.state = self.state.transition(
            State.INITIAL,
            State.SKIPPED,
            (self.required is False, "required"),
        )

    @notify_listeners
    def start(self) -> None:
        self.state.assert_in(State.INITIAL)
        self.provider.move_calibration_nozzle_to_bottom_camera()

    @notify_listeners
    def calibrate(self) -> CameraCalibrationResult:
        self.state = self.state.transition((State.INITIAL, State.ERRORED, State.CALIBRATED), State.CALIBRATING)

        self.result = None

        self.notify_listeners()

        self.result = self.provider.calibrate_bottom_camera(options=self.options)

        match self.result:
            case Ok():
                self.state = State.CALIBRATED
            case Err():
                self.state = State.ERRORED

        return self.result

    @notify_listeners
    def adjust_options(self, options: NozzleMeasureOptions):
        self.options = options

    @notify_listeners
    def confirm(self):
        self.state = self.state.transition(State.CALIBRATED, State.CONFIRMED)
