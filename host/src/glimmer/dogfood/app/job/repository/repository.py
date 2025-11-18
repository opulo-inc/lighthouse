# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from glimmer.dogfood.app.job.job import Job

from . import serialization


@dataclass
class Repository:
    path: Path

    def load(self) -> Job:
        return serialization.load(self.path)

    def save(self, job: Job):
        serialization.save(job, self.path)
