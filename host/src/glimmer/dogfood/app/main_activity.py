# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from glimmer.dogfood.framework import BaseActivity

from .job import ConfigureJobActivity, JobConfig
from .preflight import Preflight, PreflightActivity
from .providers import AppProvider, PreflightProvider


@dataclass(kw_only=True)
class MainActivity(BaseActivity):
    provider: AppProvider
    job_config: JobConfig = field(init=False, repr=False)

    def __post_init__(self):
        self.job_config = JobConfig.load()

    @property
    @override
    def state(self):
        return {}

    @override
    def on_resume(self) -> None:
        self.navigator.push(
            lambda: ConfigureJobActivity(
                config=self.job_config,
                # TODO: It might make sense in the future to make it where the application can resolve activities by
                # name, allowing `self.navigator.push("preflight")`, avoiding the need to pass a function. This works
                # well enough for now.
                go_to_preflight=self.go_to_preflight,
            )
        )

    def go_to_preflight(self):
        preflight_provider = PreflightProvider.create(
            app_provider=self.provider,
            job_config=self.job_config,
        )
        preflight = Preflight(provider=preflight_provider)

        self.navigator.replace(
            lambda: PreflightActivity(
                preflight=preflight,
            )
        )
