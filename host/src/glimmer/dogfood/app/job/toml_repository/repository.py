# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import override

from glimmer.common import logging
from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.dogfood.app.job.models import Job
from glimmer.dogfood.app.job.repository import IRepository, RepositoryError

from . import serialization


@dataclass
class TOMLRepository(ChangeNotifier, IRepository):
    path: Path

    _job: Job | None = field(init=False, default=None)
    _log: logging.Logger = field(init=False, repr=False, default_factory=lambda: logging.prefix("job.toml_repository"))

    @classmethod
    def create_and_load(cls, path: Path):
        repository = cls(path)
        repository.load()
        return repository

    @notify_listeners
    def load(self) -> Job:
        self._job = serialization.load(self.path)
        self._log.success(f"loaded job from {self.path}")
        return self._job

    @override
    def get(self) -> Job:
        if self._job is None:
            msg = "job has not been loaded"
            raise RepositoryError(msg)
        return self._job

    @override
    @notify_listeners
    def save(self):
        if self._job is None:
            return

        serialization.save(self._job, self.path)

        self._log.success(f"saved job to {self.path}")
