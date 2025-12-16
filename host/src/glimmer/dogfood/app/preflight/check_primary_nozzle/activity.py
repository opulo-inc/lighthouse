# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, override

from glimmer.common.geometry import Vec3, Vec3Like
from glimmer.dogfood.framework import BaseActivity, action

from . import schema as s
from .service import CheckPrimaryNozzleService


@dataclass(kw_only=True)
class CheckPrimaryNozzleActivity(BaseActivity):
    service: Final[CheckPrimaryNozzleService]

    def __post_init__(self):
        self.service.add_listener(self.notify_listeners)

    @property
    @override
    def state(self) -> s.CheckPrimaryNozzle:
        return s.CheckPrimaryNozzle.from_model(self.service.check)

    @override
    def on_start(self):
        self.run_action(self.prepare)

    @action
    def prepare(self):
        self.service.prepare()

    @action
    def move_to_reference(self):
        self.service.move_to_reference()

    @action
    def adjust_position(self, position: Vec3Like):
        self.service.adjust_position(Vec3(position))

    @action
    def confirm(self):
        self.service.confirm()
        self.context.pop_activity(value="confirmed")

    @action
    def skip(self):
        self.service.skip()
        self.context.pop_activity(value="skipped")

    @action
    def cancel(self):
        self.service.cancel()
        self.context.pop_activity(value="cancelled")
