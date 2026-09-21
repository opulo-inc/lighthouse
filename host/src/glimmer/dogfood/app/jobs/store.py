# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, Protocol, override

from glimmer.common import logging, pathlib_ext
from glimmer.dogfood.app import job as jobpkg
from glimmer.dogfood.common import store as storepkg


class IStore(Protocol):
    def list(self) -> Sequence[str]: ...
    def load(self, name: str) -> jobpkg.Job: ...
    def save(self, job: jobpkg.Job) -> None: ...
    def delete(self, name: str) -> None: ...

    def export_toml(self, name: str) -> str: ...
    def import_toml(self, name: str, src: str): ...


@dataclass(kw_only=True, slots=True)
class MemoryStore(IStore):
    """Jobs store that doesn't persist to disk, used for testing."""

    _store: Final[storepkg.collection.MemoryStore[jobpkg.Job, str]] = field(
        init=False, repr=False, default_factory=storepkg.collection.MemoryStore[jobpkg.Job, str]
    )

    @override
    def list(self) -> Sequence[str]:
        return list(self._store.list_ids())

    @override
    def load(self, name: str) -> jobpkg.Job:
        return self._store.get(name)

    @override
    def save(self, job: jobpkg.Job) -> None:
        self._store.save(job.name, job)

    @override
    def delete(self, name: str) -> None:
        self._store.delete(name)

    @override
    def export_toml(self, name: str) -> str:
        job = self.load(name)
        return jobpkg.toml.encoder.encode(job)

    @override
    def import_toml(self, name: str, src: str):
        job = jobpkg.toml.decoder.decode(src)
        job.name = name
        self.save(job)


@dataclass(kw_only=True, slots=True)
class FileStore(IStore):
    """Jobs store that saves and loads jobs from disk."""

    config_path: Final[Path]
    """Path to the config root, jobs are expected to be in `{config_root}/jobs`."""

    _log: Final[logging.Logger] = field(
        init=False,
        repr=False,
        default_factory=lambda: logging.named("jobs.store"),
    )

    def __post_init__(self):
        self.jobs_path.mkdir(parents=True, exist_ok=True)

    @property
    def jobs_path(self) -> Path:
        return self.config_path / "jobs"

    def path_to(self, name: str) -> Path:
        return pathlib_ext.safe_join(self.jobs_path, name).with_suffix(".toml")

    @override
    def list(self):
        return [p.stem for p in self.jobs_path.glob("*.toml")]

    @override
    def load(self, name: str) -> jobpkg.Job:
        path = self.path_to(name)

        if not path.exists():
            msg = f"job '{name}' does not exist, expected at '{path!s}'"
            raise storepkg.DoesNotExistError(msg)

        with path.open("r") as src:
            job = jobpkg.toml.decoder.decode_from(src)
            job.name = name
            return job

    @override
    def save(self, job):
        with self.path_to(job.name).open("w") as dst:
            jobpkg.toml.encoder.encode_to(job, dst)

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
