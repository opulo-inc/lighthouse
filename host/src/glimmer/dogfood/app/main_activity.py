# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from glimmer.dogfood.framework import BaseActivity

from .config import JobConfig
from .flight.flight import Flight
from .flight.flight_activity import FlightActivity
from .flight.pnp_provider import Provider as FlightProvider
from .flight.repository import Repository as FlightRepository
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
    def on_start(self) -> None:
        self.context.push_activity(
            SetupJobActivity(
                job_config=self.job_config,
            ),
            on_popped=self.handle_setup_job_popped,
        )

    def handle_setup_job_popped(self, activity, value):
        if value == "preflight":
            # TODO: This is hacked in to go straight to flight for testing.
            self.go_directly_to_flight()
            # self.go_to_preflight()

    def go_to_preflight(self):
        self.provider.update_photon_feeders(self.job_config)

        provider = PreflightProvider(
            pnp=self.provider.pnp,
            feeders=self.provider.photon_feeders,
        )

        preflight = Preflight.create_from_job_config_and_pnp(
            job_config=self.job_config,
            pnp=self.provider.pnp,
        )

        preflight_sequence = PreflightSequence(provider=provider, preflight=preflight)

        self.context.push_activity(
            PreflightActivity(
                preflight=preflight_sequence,
            )
        )

    def go_directly_to_flight(self):
        self.provider.update_photon_feeders(self.job_config)
        self.provider.photon_feeders.initialize_feeders()

        self.provider.pnp.set_homed()
        self.provider.pnp.set_xy_calibrated()

        provider = FlightProvider(pnp_=self.provider.pnp, feeders_=self.provider.photon_feeders)
        repository = FlightRepository.create(job_config=self.job_config)

        flight = Flight.create(provider=provider, repository=repository)

        self.context.push_activity(
            FlightActivity(flight=flight),
        )
