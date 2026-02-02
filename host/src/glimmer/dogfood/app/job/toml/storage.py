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

from . import serialization


@dataclass(repr=False)
class Storage:
    root_path: Final[Path]
    scheduler: Final[Scheduler | None] = field(default=None, kw_only=True)

    _path: Path | None = None
    _log: logging.Logger = field(init=False, repr=False, default_factory=lambda: logging.prefix("job.toml_repository"))

    @classmethod
    def create_and_load(cls, root_path: Path, job_file: Path | str):
        repository = cls(root_path)
        repository.load(filename=job_file)
        return repository

    def load(self, *, filename: Path | str = "job.toml") -> Job:
        self._path = self.root_path / filename
        job = serialization.load(self._path)
        self._log.success(f"loaded job from '{self._path}'")
        return job

    def save(self, job: Job):
        if self._path is None:
            msg = "job has not been loaded; cannot save"
            raise StoreError(msg)

        if self.scheduler is not None:
            self.scheduler.spawn(self._do_save, path=self._path, job=job)
        else:
            self._do_save(path=self._path, job=job)

    def _do_save(self, *, path: Path, job: Job):
        serialization.save(job, path)
        self._log.success(f"saved job to '{path}'")
