# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from copy import deepcopy
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, Protocol

from glimmer.common import logging
from glimmer.common.events import Emitter
from glimmer.dogfood.app import job as jobpkg
from glimmer.dogfood.common import store as storepkg

from .store import Store

type IStore = storepkg.collection.IStore[jobpkg.Job, str]


class IReadOnlyService(Protocol):
    on_list_changed: Final[Emitter[Sequence[str]]]

    def list(self) -> Sequence[str]: ...


@dataclass(kw_only=True)
class Service:
    store: Final[IStore]

    on_list_changed: Final[Emitter[Sequence[str]]] = field(default_factory=Emitter)

    log: Final[logging.Logger] = field(init=False, repr=False, default=logging.named("jobs.service"))

    @classmethod
    def create_with_config_path(cls, config_path: Path):
        return cls(store=Store(config_path=config_path))

    def _notify_list_changed(self):
        self.on_list_changed.emit(list(self.store.list_ids()))

    def list(self) -> Sequence[str]:
        return list(self.store.list_ids())

    def create(self, name: str) -> jobpkg.Job:
        job = self.save(jobpkg.Job(name=name))
        self._notify_list_changed()
        return job

    def save(self, job: jobpkg.Job) -> jobpkg.Job:
        self.store.save(job.name, job)
        self.log.success(f"saved '{job.name}'")
        return job

    def load(self, name: str) -> jobpkg.Job:
        return self.store.get(name)

    def delete(self, name: str):
        self.store.delete(name)
        self.log.info(f"deleted '{name}'")
        self._notify_list_changed()

    def rename(self, name: str, new_name: str):
        job = self.store.get(name)
        job.name = new_name

        self.store.save(job.name, job)
        self.store.delete(name)

        self.log.success(f"renamed '{name}' to '{new_name}'")

        self._notify_list_changed()

        return job

    def duplicate(self, name: str, new_name: str):
        job = self.store.get(name)
        job = deepcopy(job)
        job.name = new_name

        self.store.save(job.name, job)

        self.log.success(f"duplicated '{name}' to '{new_name}'")
        self._notify_list_changed()

        return job
