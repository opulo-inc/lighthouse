# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import override

from glimmer.dogfood.app.job.models import Job
from glimmer.dogfood.app.job.repository import IRepository

from . import serialization


@dataclass
class TOMLRepository(IRepository):
    path: Path

    _job: Job | None = field(init=False, default=None)

    def load(self) -> Job:
        self._job = serialization.load(self.path)
        return self._job

    @override
    def get(self) -> Job:
        return self._job or Job()

    @override
    def save(self, job: Job):
        self._job = job
        serialization.save(job, self.path)
