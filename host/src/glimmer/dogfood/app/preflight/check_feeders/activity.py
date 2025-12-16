# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, override

from glimmer.dogfood.app.preflight.check_feeder.activity import CheckFeederActivity
from glimmer.dogfood.framework import BaseActivity, action

from . import schema as s
from .service import CheckFeedersService


@dataclass(kw_only=True)
class CheckFeedersActivity(BaseActivity):
    service: Final[CheckFeedersService]

    @property
    @override
    def state(self) -> s.CheckFeeders:
        return s.CheckFeeders.from_model(self.service.check)

    def __post_init__(self):
        self.service.add_listener(self._handle_changed)

    def _handle_changed(self):
        self.notify_listeners()
        self._maybe_launch_check_activity()

    def _maybe_launch_check_activity(self):
        if not self.context.is_current:
            return

        if (check := self.service.current_check_feeder_service) is None:
            return

        self.context.push_activity(
            CheckFeederActivity(service=check),
        )

    @override
    def on_start(self):
        if self.service.check.is_optional:
            return

        self.run_action(self.prepare)

    @override
    def on_resume(self) -> None:
        if self.service.check.was_cancelled:
            self.context.pop_activity(value="cancelled")
            return

        self._maybe_launch_check_activity()

    @action
    def prepare(self):
        self.service.prepare()

    @action
    def start_checking(self):
        self.service.start_checking()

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
