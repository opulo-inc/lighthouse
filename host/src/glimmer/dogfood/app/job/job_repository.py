# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.dogfood.app.feeders.photon_feeders import PhotonFeeders
from glimmer.photonio import PhotonIO

from .job import Job
from .job_config import JobConfig


class IJobRepository(Protocol):
    def create_job(self) -> Job: ...
    def get_job(self) -> Job: ...
    def create_feeders(self) -> PhotonFeeders: ...
    def get_feeders(self) -> PhotonFeeders: ...


@dataclass(slots=True, kw_only=True)
class JobRepository(IJobRepository):
    config: JobConfig
    photonio: PhotonIO

    _job: Job | None = field(init=False, default=None)
    _feeders: PhotonFeeders | None = field(init=False, default=None)

    @override
    def create_job(self):
        self._job = Job(config=self.config)
        return self._job

    @override
    def get_job(self):
        if self._job is None:
            msg = "no job has been created"
            raise LookupError(msg)
        return self._job

    @override
    def create_feeders(self):
        self._feeders = PhotonFeeders(
            photonio=self.photonio,
        )
        self._feeders.create_feeders(self.config.feeders)
        return self._feeders

    @override
    def get_feeders(self):
        if self._feeders is None:
            msg = "no feeders have been created"
            raise LookupError(msg)
        return self._feeders
