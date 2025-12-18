# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec3, Vec3Like
from glimmer.dogfood.framework import BaseActivity, action

from . import schema as s
from .service import CheckBottomCameraService


@dataclass(kw_only=True)
class CheckBottomCameraActivity(BaseActivity):
    service: CheckBottomCameraService

    def __post_init__(self):
        self.service.add_listener(self.notify_listeners)

    @property
    @override
    def state(self) -> s.CheckBottomCamera:
        return s.CheckBottomCamera.from_model(
            self.service.check,
            position_result_image_url=self.service.position_result_image_url,
            pixels_per_mm_result_image_url=self.service.pixels_per_mm_result_image_url,
        )

    @override
    def on_start(self):
        self.run_action(self.prepare)

    @action
    def prepare(self):
        self.service.prepare()

    @action
    def move_to_start(self):
        self.service.move_to_start()
        self.run_action(self.measure_position)

    @action
    def measure_position(self):
        self.service.measure_position()

    @action
    def adjust_position(self, position: Vec3Like):
        self.service.adjust_position(Vec3(position))

    @action
    def adjust_options(self, options: s.MeasureNozzleOptions):
        self.service.adjust_options(options)

    @action
    def confirm_measured_position(self):
        self.service.confirm_measured_position()
        self.run_action(self.measure_pixels_per_mm)

    @action
    def confirm_manual_position(self):
        self.service.confirm_manual_position()
        self.run_action(self.measure_pixels_per_mm)

    @action
    def measure_pixels_per_mm(self):
        self.service.measure_pixels_per_mm()

    @action
    def confirm_measured_pixels_per_mm(self):
        self.service.confirm_measured_pixels_per_mm()
        self.context.pop_activity(value="confirmed")

    @action
    def confirm_manual_pixels_per_mm(self):
        self.service.confirm_manual_pixels_per_mm()
        self.context.pop_activity(value="confirmed")

    @action
    def skip(self):
        self.service.skip()
        self.context.pop_activity(value="skipped")

    @action
    def cancel(self):
        self.service.cancel()
        self.context.pop_activity(value="cancelled")
