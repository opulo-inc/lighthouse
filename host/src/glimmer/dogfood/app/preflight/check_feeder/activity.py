# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec3, Vec3Like
from glimmer.dogfood.framework import BaseActivity, action

from . import schema as s
from .service import CheckFeederService


@dataclass(kw_only=True)
class CheckFeederActivity(BaseActivity):
    service: CheckFeederService

    def __post_init__(self):
        self.service.add_listener(self.notify_listeners)

    @property
    @override
    def state(self) -> s.CheckFeeder:
        return s.CheckFeeder.from_model(self.service.check)

    @override
    def on_start(self):
        if self.service.check.is_optional:
            return

        self.run_action(self.check_presence)

    @action
    def check_presence(self):
        self.service.check_presence()

    @action
    def check_pick_position(self):
        self.service.check_pick_position()

    @action
    def adjust_pick_position(self, position: Vec3Like):
        self.service.adjust_pick_position(Vec3(position))

    @action
    def confirm_pick_position(self):
        self.service.confirm_pick_position()
        self.context.pop_activity(value="confirmed")

    @action
    def skip(self):
        self.service.skip()
        self.context.pop_activity(value="skipped")

    @action
    def cancel(self):
        self.service.cancel()
        self.context.pop_activity(value="cancelled")
