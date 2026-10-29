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
from glimmer.common.result import Err, Ok, Result
from glimmer.dogfood.app import job as jobpkg

from . import pos_importer
from .model import Project
from .storage import FileStorage, IStorage, MemoryStorage


class IReadOnlyService(Protocol):
    on_list_changed: Final[Emitter[Sequence[str]]]

    def list(self) -> Sequence[str]: ...


_log = logging.named("jobs.service")


@dataclass(kw_only=True)
class Service:
    storage: Final[IStorage]

    on_list_changed: Final[Emitter[Sequence[str]]] = field(default_factory=Emitter)

    @classmethod
    def create_with_memory_storage(cls):
        return cls(storage=MemoryStorage())

    @classmethod
    def create_with_file_storage(cls, config_path: Path):
        return cls(storage=FileStorage(config_path=config_path))

    def _notify_list_changed(self):
        self.on_list_changed.emit(list(self.storage.list()))

    def list(self) -> Sequence[str]:
        return list(self.storage.list())

    def create(self, name: str) -> Project:
        value = self.save(Project(job=jobpkg.Job(name=name), feeders=[]))
        self._notify_list_changed()
        return value

    def save(self, project: Project) -> Project:
        self.storage.save(project)
        _log.success(f"saved '{project.job.name}'")
        return project

    def load(self, name: str) -> Project:
        return self.storage.load(name)

    def delete(self, name: str):
        self.storage.delete(name)
        _log.info(f"deleted '{name}'")
        self._notify_list_changed()

    def rename(self, name: str, new_name: str) -> Project:
        value = self.storage.load(name)

        if name == new_name:
            _log.info(f"new name '{new_name}' is same as old name, skipping rename")
            return value

        value.job.name = new_name

        self.storage.save(value)
        self.storage.delete(name)

        _log.success(f"renamed '{name}' to '{new_name}'")

        self._notify_list_changed()

        return value

    def duplicate(self, name: str, new_name: str):
        project = self.storage.load(name)
        project = deepcopy(project)
        project.job.name = new_name

        self.storage.save(project)

        _log.success(f"duplicated '{name}' to '{new_name}'")
        self._notify_list_changed()

        return project

    def export_toml(self, name: str) -> str:
        return self.storage.export_toml(name)

    def import_toml(self, name: str, src: str):
        self.storage.import_toml(name, src)
        self._notify_list_changed()

    def import_pos(self, name: str, src: str) -> Result[Project]:
        match pos_importer.import_from_str(name, src):
            case Ok(value):
                self.storage.save(value)
                self._notify_list_changed()
                return Ok(value)
            case Err() as err:
                return err
