# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.canvas2d import IImageBitmap
from glimmer.common.geometry import Vec2
from glimmer.common.result import Err, Ok, Result
from glimmer.dogfood.framework import action

from .base_step_activity import BaseStepActivity, WithSkip
from .check_bottom_camera import CameraCalibrationResult, CheckBottomCamera, NozzleMeasureOptions


@dataclass(slots=True, kw_only=True, frozen=True)
class CameraCalibrationSummary:
    image: IImageBitmap
    position: Vec2
    pixels_per_mm: float
    image_size: tuple[int, int]
    is_y_flipped: bool

    @classmethod
    def create(cls, result: CameraCalibrationResult | None) -> Result[CameraCalibrationSummary, Exception] | None:
        match result:
            case None:
                return None
            case Ok(value):
                return Ok(
                    cls(
                        image=value.annotated_image,
                        position=value.pose.position,
                        pixels_per_mm=value.pose.pixels_per_mm,
                        image_size=value.pose.image_size,
                        is_y_flipped=bool(value.pose.is_y_flipped),
                    )
                )
            case Err():
                return result


@dataclass(slots=True, kw_only=True, frozen=True)
class State:
    state: CheckBottomCamera.State
    result: Result[CameraCalibrationSummary, Exception] | None
    options: NozzleMeasureOptions

    @classmethod
    def create(cls, model: CheckBottomCamera) -> State:
        return cls(
            state=model.state,
            result=CameraCalibrationSummary.create(model.result),
            options=model.options,
        )


@dataclass(kw_only=True)
class CheckBottomCameraActivity(WithSkip, BaseStepActivity):
    State = State

    check_bottom_camera: CheckBottomCamera

    def __post_init__(self):
        self.check_bottom_camera.add_listener(self.notify_listeners)

    @property
    @override
    def state(self) -> State:
        return State.create(self.check_bottom_camera)

    @override
    def on_start(self):
        if self.check_bottom_camera.required:
            self.run_action(self.start)

    @override
    def on_skip(self):
        self.check_bottom_camera.skip()

    @action
    def start(self):
        self.check_bottom_camera.start()
        self.run_action(self.calibrate)

    @action
    def calibrate(self):
        self.check_bottom_camera.calibrate()

    @action
    def adjust_options(self, options: NozzleMeasureOptions):
        self.check_bottom_camera.adjust_options(options)

    @action
    def confirm(self):
        self.check_bottom_camera.confirm()
        self.complete_activity()
