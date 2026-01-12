# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, override

from glimmer.common import logging
from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.dogfood2.app.job.models import Job
from glimmer.dogfood2.app.job.repository import IRepository, RepositoryError
from glimmer.dogfood2.common.background import Scheduler

from . import serialization


@dataclass(repr=False)
class Repository(ChangeNotifier, IRepository):
    root_path: Final[Path]
    scheduler: Final[Scheduler | None] = field(default=None, kw_only=True)

    _current_path: Path | None = None

    _job: Job | None = field(init=False, default=None)
    _log: logging.Logger = field(init=False, repr=False, default_factory=lambda: logging.prefix("job.toml_repository"))

    @classmethod
    def create_and_load(cls, root_path: Path, job_file: Path | str):
        repository = cls(root_path)
        repository.load(filename=job_file)
        return repository

    @notify_listeners
    def load(self, *, filename: Path | str = "job.toml"):
        self._current_path = self.root_path / filename
        self._job = serialization.load(self._current_path)
        self._log.success(f"loaded job from '{self._current_path}'")

    @override
    def get(self) -> Job:
        if self._job is None:
            msg = "job has not been loaded"
            raise RepositoryError(msg)
        return self._job

    @override
    @notify_listeners
    def save(self):
        if self._job is None or self._current_path is None:
            return

        if self.scheduler is None:
            self._do_save()
            return

        self.scheduler.spawn(self._do_save)

    def _do_save(self):
        if self._job is None or self._current_path is None:
            return

        serialization.save(self._job, self._current_path)
        self._log.success(f"saved job to '{self._current_path}'")
