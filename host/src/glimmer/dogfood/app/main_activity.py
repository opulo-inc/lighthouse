# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.dogfood.app.preflight.preflight.activity import PreflightActivity
from glimmer.dogfood.framework import BaseActivity

from .app.app import App
from .setup_job import SetupJobActivity


@dataclass(kw_only=True)
class MainActivity(BaseActivity):
    app: App

    @property
    @override
    def state(self):
        return {}

    @override
    def on_start(self) -> None:
        self._start_setup_job()

    def _start_setup_job(self):
        self.context.push_activity(
            SetupJobActivity(
                repository=self.app.job_repository,
            ),
            on_popped=self._handle_setup_job_popped,
        )

    def _handle_setup_job_popped(self, activity, value):
        if value == "preflight":
            self._start_preflight()
            return
        # TODO: This is hacked in to go straight to flight for testing.
        if value == "flight":
            # self._go_directly_to_flight()
            return

    def _start_preflight(self):
        preflight_service = self.app.start_preflight()

        self.context.push_activity(
            PreflightActivity(
                service=preflight_service,
            ),
            on_popped=self._handle_preflight_popped,
        )

    def _handle_preflight_popped(self, activity, value):
        if value == "completed":
            # self._start_flight()
            return

        self._start_setup_job()
