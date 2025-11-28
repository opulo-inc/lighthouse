# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec2, Vec2Like
from glimmer.dogfood.framework import BaseActivity, action

from . import schema as s
from .service import CheckBottomCameraService
from .values import MeasureOptions


@dataclass(kw_only=True)
class CheckBottomCameraActivity(BaseActivity):
    service: CheckBottomCameraService

    def __post_init__(self):
        self.service.add_listener(self.notify_listeners)

    @property
    @override
    def state(self) -> s.State:
        return s.State.from_service(self.service)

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
    def adjust_position_xy(self, xy: Vec2Like):
        self.service.adjust_position_xy(Vec2(xy))

    @action
    def adjust_options(self, options: MeasureOptions):
        self.service.adjust_options(options)

    @action
    def confirm_position(self):
        self.service.confirm_position()
        self.run_action(self.measure_pixels_per_mm)

    @action
    def measure_pixels_per_mm(self):
        self.service.measure_pixels_per_mm()

    @action
    def confirm_pixels_per_mm(self):
        self.service.confirm_pixels_per_mm()
        self.context.pop_activity()

    @action
    def skip(self):
        self.service.skip()
        self.context.pop_activity()
