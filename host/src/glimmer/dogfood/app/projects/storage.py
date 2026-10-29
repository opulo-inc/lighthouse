# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, Protocol, override

from glimmer.common import pathlib_ext
from glimmer.dogfood.common import store as storepkg

from . import toml
from .model import Project


class IStorage(Protocol):
    def list(self) -> Sequence[str]: ...
    def load(self, name: str) -> Project: ...
    def save(self, project: Project) -> None: ...
    def delete(self, name: str) -> None: ...

    def export_toml(self, name: str) -> str: ...
    def import_toml(self, name: str, src: str): ...


@dataclass(kw_only=True, slots=True)
class MemoryStorage(IStorage):
    """Store that doesn't persist to disk, used for testing."""

    _items: dict[str, Project] = field(init=False, repr=False, default_factory=dict)

    @override
    def list(self) -> Sequence[str]:
        return list(self._items.keys())

    @override
    def load(self, name: str) -> Project:
        return self._items[name]

    @override
    def save(self, project: Project) -> None:
        self._items[project.job.name] = project

    @override
    def delete(self, name: str) -> None:
        self._items.pop(name, None)

    @override
    def export_toml(self, name: str) -> str:
        project = self.load(name)
        return toml.encoder.encode(project)

    @override
    def import_toml(self, name: str, src: str):
        job_and_feeders = toml.decoder.decode(src)
        job_and_feeders.job.name = name
        self.save(job_and_feeders)


@dataclass(kw_only=True, slots=True)
class FileStorage(IStorage):
    """Saves and loads projects from disk."""

    config_path: Final[Path]
    """Path to the config root, projects are expected to be in `{config_root}/jobs`."""

    def __post_init__(self):
        self.projects_path.mkdir(parents=True, exist_ok=True)

    @property
    def projects_path(self) -> Path:
        return self.config_path / "jobs"

    def path_to(self, name: str) -> Path:
        return pathlib_ext.safe_join(self.projects_path, name).with_suffix(".toml")

    @override
    def list(self):
        return [p.stem for p in self.projects_path.glob("*.toml")]

    @override
    def load(self, name: str):
        path = self.path_to(name)

        if not path.exists():
            msg = f"project '{name}' does not exist, expected at '{path!s}'"
            raise storepkg.DoesNotExistError(msg)

        with path.open("r") as src:
            project = toml.decoder.decode_from(src)
            project.job.name = name
            return project

    @override
    def save(self, project):
        with self.path_to(project.job.name).open("w") as dst:
            toml.encoder.encode_to(project, dst)

    @override
    def delete(self, name):
        path = self.path_to(name)
        path.unlink(missing_ok=True)

    @override
    def export_toml(self, name: str) -> str:
        path = self.path_to(name)
        if not path.exists():
            msg = f"job '{name}' does not exist, expected at '{path!s}'"
            raise storepkg.DoesNotExistError(msg)
        return path.read_text()

    @override
    def import_toml(self, name: str, src: str) -> None:
        path = self.path_to(name)
        path.write_text(src)
