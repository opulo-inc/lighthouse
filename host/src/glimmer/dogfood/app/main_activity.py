# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from glimmer.dogfood.app.providers import AppProvider, PreflightProvider
from glimmer.dogfood.framework import BaseActivity

from .job.config_repository import ConfigRepository
from .job.configure_job_activity import ConfigureJobActivity
from .job.job_repository import JobRepository
from .preflight import Preflight, PreflightActivity


@dataclass(kw_only=True)
class MainActivity(BaseActivity):
    provider: AppProvider
    config_repository: ConfigRepository = field(init=False, repr=False)

    def __post_init__(self):
        self.config_repository = ConfigRepository()
        self.config_repository.load()

    @property
    @override
    def state(self):
        return {}

    @override
    def on_resume(self) -> None:
        self.navigator.push(
            lambda: ConfigureJobActivity(
                repository=self.config_repository,
                # TODO: It might make sense in the future to make it where the application can resolve activities by
                # name, allowing `self.navigator.push("preflight")`, avoiding the need to pass a function. This works
                # well enough for now.
                go_to_preflight=self.go_to_preflight,
            )
        )

    def go_to_preflight(self):
        # TODO: This logic for creating a Job, Feeders, and a Preflight from a Config should probably be moved
        # elsewhere.
        job_repo = JobRepository(
            config=self.config_repository.get(),
            photonio=self.provider.photonio,
        )
        job = job_repo.create_job()
        feeders = job_repo.create_feeders()

        preflight = Preflight(
            provider=PreflightProvider(
                pnp_=self.provider.pnp,
                job_=job,
                feeders_=feeders,
            )
        )

        self.navigator.replace(
            lambda: PreflightActivity(
                preflight=preflight,
            )
        )
