# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from contextlib import suppress
from dataclasses import dataclass
from typing import Final, Protocol

from glimmer.dogfood.app.feeders.feeder_services import FeederServices
from glimmer.dogfood.app.feeders.photon_feeders import PhotonFeeder, PhotonFeeders
from glimmer.dogfood.app.job import Feeder
from glimmer.dogfood.app.job import IRepository as JobRepository
from glimmer.photonio import PhotonIO


@dataclass(kw_only=True, slots=True)
class AppFeederServices:
    """Holds feeder services as well as handling updating feeder configuration from the active job."""

    photon_feeders: Final[PhotonFeeders]
    feeders: Final[FeederServices]

    _updaters: Final[Sequence[_IFeederUpdater]]

    @classmethod
    def create(cls, *, job_repository: JobRepository, photonio: PhotonIO):
        photon_feeders = PhotonFeeders(photonio=photonio)
        feeders = FeederServices(services=[photon_feeders])
        updaters = [
            _PhotonUpdater(repository=job_repository, photon_feeders=photon_feeders),
        ]

        return cls(
            photon_feeders=photon_feeders,
            feeders=feeders,
            _updaters=updaters,
        )

    def update_feeders(self):
        for updater in self._updaters:
            updater.update_feeders()


class _IFeederUpdater(Protocol):
    def update_feeders(self): ...


@dataclass(kw_only=True, slots=True, frozen=True)
class _PhotonUpdater:
    """Handles updating `PhotonFeeders` from job configuration"""

    repository: Final[JobRepository]
    photon_feeders: Final[PhotonFeeders]

    def __post_init__(self):
        self.repository.add_listener(self.handle_repository_saved)

    def handle_repository_saved(self):
        self.update_feeders()

    def update_feeders(self):
        job = self.repository.get()
        job_feeders = [f for f in job.feeders.values() if f.type == "photon"]
        photon_feeders = self.photon_feeders

        incoming = {f.photon_address for f in job_feeders}
        existing = {f.address for f in photon_feeders.feeders.values()}

        removed = existing.difference(incoming)

        for address in removed:
            photon_feeders.remove_feeder(address)

        for job_feeder in job_feeders:
            self.update_feeder(job_feeder)

    def update_feeder(self, job_feeder: Feeder) -> PhotonFeeder | None:
        if job_feeder.type != "photon":
            return None

        photon_feeder = None

        with suppress(KeyError):
            photon_feeder = self.photon_feeders.get_photon_feeder(job_feeder.photon_address)

        if not photon_feeder:
            photon_feeder = PhotonFeeder(
                parent=self.photon_feeders,
                address=job_feeder.photon_address,
            )

        photon_feeder.name = job_feeder.name
        photon_feeder.is_enabled = job_feeder.is_enabled
        photon_feeder.nozzle = job_feeder.nozzle
        photon_feeder.part_name = job_feeder.part
        photon_feeder.pick_position = job_feeder.pick_position
        photon_feeder.feed_distance_mm = job_feeder.feed_distance_mm
