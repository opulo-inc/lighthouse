# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from contextlib import suppress
from dataclasses import dataclass

from glimmer.dogfood.app.job import Feeder, IRepository

from .photon_feeders import PhotonFeeder, PhotonFeeders


@dataclass(kw_only=True, slots=True)
class JobPhotonFeedersAdapter:
    repository: IRepository
    photon_feeders: PhotonFeeders

    def __post_init__(self):
        self.repository.add_listener(self.handle_repository_saved)

    def handle_repository_saved(self):
        self.update_feeders()

    def update_feeders(self):
        job = self.repository.get()
        job_feeders = [f for f in job.feeders.values() if f.type == "photon"]
        photon_feeders = self.photon_feeders

        incoming = {f.photon_address for f in job_feeders}
        existing = {f.address for f in photon_feeders.feeders}

        removed = existing.difference(incoming)

        for address in removed:
            photon_feeders.remove(address)

        for job_feeder in job_feeders:
            self.update_feeder(job_feeder)

    def update_feeder(self, job_feeder: Feeder) -> PhotonFeeder | None:
        if job_feeder.type != "photon":
            return None

        photon_feeder = None
        with suppress(KeyError):
            photon_feeder = self.photon_feeders.get_by_address(job_feeder.photon_address)

        if not photon_feeder:
            photon_feeder = PhotonFeeder(
                parent=self.photon_feeders,
                address=job_feeder.photon_address,
            )

        photon_feeder.name = job_feeder.name
        photon_feeder.is_enabled = job_feeder.is_enabled
        photon_feeder.nozzle = job_feeder.nozzle
        photon_feeder.part = job_feeder.part
        photon_feeder.pick_xyz = job_feeder.pick_position
        photon_feeder.feed_distance_mm = job_feeder.feed_distance_mm
