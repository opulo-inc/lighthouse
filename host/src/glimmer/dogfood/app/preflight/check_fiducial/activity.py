# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, override

from glimmer.common.geometry import Vec2, Vec2Like
from glimmer.dogfood.app.preflight.common.image_service import IImageService
from glimmer.dogfood.framework import BaseActivity, action

from . import schema as s
from .service import CheckFiducialService


@dataclass(kw_only=True)
class CheckFiducialActivity(BaseActivity):
    service: Final[CheckFiducialService]
    image_service: IImageService | None = None

    def __post_init__(self):
        self.service.add_listener(self.notify_listeners)

    @property
    @override
    def state(self) -> s.CheckFiducial:
        return s.CheckFiducial.from_model(self.service.check)

    @override
    def on_start(self):
        self.run_action(self.prepare)

    @action
    def prepare(self):
        self.service.prepare()

    @action
    def move_to_start(self):
        self.service.move_to_start()
        self.run_action(self.measure)

    @action
    def measure(self):
        self.service.measure()

    @action
    def adjust_position(self, position: Vec2Like):
        self.service.adjust_position(Vec2(position))

    @action
    def adjust_options(self, options: s.MeasureFiducialOptions):
        self.service.adjust_options(options)

    @action
    def confirm_measured(self):
        self.service.confirm_measured()
        self.context.pop_activity(value="confirmed")

    @action
    def confirm_manual(self):
        self.service.confirm_manual()
        self.context.pop_activity(value="confirmed")

    @action
    def skip(self):
        self.service.skip()
        self.context.pop_activity(value="skipped")

    @action
    def cancel(self):
        self.service.cancel()
        self.context.pop_activity(value="cancelled")
