# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.dogfood.framework import BaseActivity, action

from . import schema as s
from .service import PreflightService
from .step_activities import create_step_activity


@dataclass(kw_only=True)
class PreflightActivity(BaseActivity):
    service: PreflightService

    @property
    @override
    def state(self):
        return s.Preflight.from_model(self.service.preflight)

    def _maybe_launch_step_activity(self):
        if not self.context.is_current:
            return

        step_service = self.service.current_step_service()

        if step_service is None:
            return

        step_activity = create_step_activity(step_service)

        self.context.push_activity(step_activity)

    @override
    def on_resume(self) -> None:
        if self.service.preflight.was_cancelled:
            self.context.pop_activity(value="cancelled")
            return

        self._maybe_launch_step_activity()

    @action
    def cancel(self):
        self.service.cancel()
        self.context.pop_activity(value="cancelled")
