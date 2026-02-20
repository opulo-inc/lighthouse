# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Final

from glimmer.common import logging
from glimmer.dogfood.app.job.models import Job
from glimmer.dogfood.common.background import Scheduler
from glimmer.dogfood.common.store import StoreError

from . import converters, serialization

_log = logging.prefix("job.toml")


def load(path: Path) -> Job:
    job_s = serialization.load(path)
    _log.success(f"loaded job from '{path}'")
    return converters.from_schema(job_s)


def save(job: Job, path: Path):
    job_s = converters.to_schema(job)
    serialization.save(job_s, path)
    _log.success(f"saved job to '{path}'")


def load_from_string(s: str) -> Job:
    job_s = serialization.load_from_string(s)
    return converters.from_schema(job_s)


def save_to_string(job: Job) -> str:
    job_s = converters.to_schema(job)
    return serialization.save_to_string(job_s)


@dataclass(repr=False)
class Storage:
    root_path: Final[Path]
    scheduler: Final[Scheduler | None] = field(default=None, kw_only=True)

    _path: Path | None = None

    def load(self, *, filename: Path | str = "job.toml") -> Job:
        self._path = self.root_path / filename
        job = load(self._path)
        return job

    def save(self, job: Job):
        if self._path is None:
            msg = "job has not been loaded; cannot save"
            raise StoreError(msg)

        if self.scheduler is not None:
            self.scheduler.spawn(save, path=self._path, job=job)
        else:
            save(job=job, path=self._path)
