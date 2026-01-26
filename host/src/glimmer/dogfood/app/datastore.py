# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Final

from glimmer.dogfood.common.background import Scheduler

from . import flight, job, preflight
from .repository import Repository


@dataclass
class Datastore:
    persistence_root: Final[Path]
    scheduler: Scheduler | None

    job: job.IRepository
    app: Repository = field(init=False)
    preflight: preflight.Repository = field(init=False)
    flight: flight.Repository = field(init=False)

    @classmethod
    def create(cls, persistence_root: Path, scheduler: Scheduler | None):
        return cls(
            persistence_root=persistence_root,
            scheduler=scheduler,
            job=job.Repository(
                root_path=persistence_root,
                scheduler=scheduler,
            ),
        )

    def __post_init__(self):
        self.app = Repository()
        self.preflight = preflight.Repository(job=self.job)
        self.flight = flight.Repository(job=self.job)

    def load(self):
        self.job.load()
