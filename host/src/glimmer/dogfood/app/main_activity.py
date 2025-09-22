# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from glimmer.dogfood.framework import BaseActivity

from .config import JobConfig
from .preflight import PreflightActivity, PreflightSequence
from .preflight.pnp_provider import Provider as PreflightProvider
from .preflight.preflight import Preflight
from .provider import AppProvider
from .setup_job import SetupJobActivity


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
            lambda: SetupJobActivity(
                job_config=self.job_config,
                # TODO: It might make sense in the future to make it where the application can resolve activities by
                # name, allowing `self.navigator.push("preflight")`, avoiding the need to pass a function. This works
                # well enough for now.
                go_to_preflight=self.go_to_preflight,
            )
        )

    def go_to_preflight(self):
        self.provider.photon_feeders.update_from_config(self.job_config.photon_feeders)

        provider = PreflightProvider(
            pnp=self.provider.pnp,
            feeders=self.provider.photon_feeders,
        )
        preflight = Preflight.create_from_job_config_and_pnp(
            job_config=self.job_config,
            pnp=self.provider.pnp,
        )
        preflight_sequence = PreflightSequence(provider=provider, preflight=preflight)

        self.navigator.replace(
            lambda: PreflightActivity(
                preflight=preflight_sequence,
            )
        )
