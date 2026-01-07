# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Final

from glimmer.dogfood2.common.background import Scheduler

from . import job, preflight


@dataclass
class Datastore:
    persistence_root: Final[Path]
    scheduler: Scheduler | None

    job: job.IRepository
    preflight: preflight.PreflightRepository = field(init=False)

    @classmethod
    def create(cls, persistence_root: Path, scheduler: Scheduler | None):
        return cls(
            persistence_root=persistence_root,
            scheduler=scheduler,
            job=job.TOMLRepository(
                root_path=persistence_root,
                scheduler=scheduler,
            ),
        )

    def __post_init__(self):
        self.preflight = preflight.PreflightRepository(job=self.job)

    def load(self):
        self.job.load()
