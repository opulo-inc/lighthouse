# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from dataclasses import dataclass, field
from pathlib import Path
from typing import Final

from glimmer.dogfood.app.preflight import PreflightRepository
from glimmer.dogfood2.app import job


@dataclass
class Datastore:
    persistence_root: Final[Path]
    job: Final[job.IRepository]
    preflight: Final[PreflightRepository] = field(init=False)

    @classmethod
    def create(cls, persistence_root: Path):
        return cls(
            persistence_root=persistence_root,
            job=job.TOMLRepository(
                root_path=persistence_root,
            ),
        )

    def __post_init__(self):
        pass
        # self.preflight = PreflightRepository(job=self.job)  # pyright: ignore[reportAttributeAccessIssue]

    def load(self):
        self.job.load()
