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
    preflight: Preflight | None = field(default=None, init=False, repr=False)
    preflight_sequence: PreflightSequence | None = field(default=None, init=False, repr=False)
    flight: Flight | None = field(default=None, init=False, repr=False)

    def __post_init__(self):
        self.job_config = JobConfig.load()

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
                job_config=self.job_config,
            ),
            on_popped=self._handle_setup_job_popped,
        )

    def _handle_setup_job_popped(self, activity, value):
        if value == "preflight":
            self._start_preflight()
            return
        # TODO: This is hacked in to go straight to flight for testing.
        if value == "flight":
            self._go_directly_to_flight()
            return

    def _start_preflight(self):
        self.provider.update_photon_feeders(self.job_config)

        provider = PreflightProvider(
            pnp=self.provider.pnp,
            feeders=self.provider.photon_feeders,
        )

        self.preflight = Preflight.create_from_job_config_and_pnp(
            job_config=self.job_config,
            pnp=self.provider.pnp,
        )

        self.preflight_sequence = PreflightSequence(provider=provider, preflight=self.preflight)

        self._launch_preflight()

    def _launch_preflight(self):
        assert self.preflight is not None
        assert self.preflight_sequence is not None

        self.context.push_activity(
            PreflightActivity(
                preflight=self.preflight_sequence,
            ),
            on_popped=self._handle_preflight_popped,
        )

    def _handle_preflight_popped(self, activity, value):
        if value == "completed":
            self._start_flight()
            return

        self._start_setup_job()

    def _start_flight(self):
        repository = FlightRepository.create(
            job_config=self.job_config,
            preflight=self.preflight,
        )
        provider = FlightProvider(pnp_=self.provider.pnp, feeders_=self.provider.photon_feeders)
        flight = Flight.create(provider=provider, repository=repository)

        self.context.push_activity(
            FlightActivity(flight=flight),
            on_popped=self._handle_flight_popped,
        )

    def _handle_flight_popped(self, activity, value):
        self.flight = None

        if value == "preflight":
            assert self.preflight_sequence
            self.preflight_sequence.restart_review()
            self._launch_preflight()
            return

        self._start_setup_job()

    def _go_directly_to_flight(self):
        self.provider.update_photon_feeders(self.job_config)
        self.provider.photon_feeders.initialize_feeders()

        self.provider.pnp.home()
        self.provider.pnp.calibrate_xy()

        self._start_flight()
