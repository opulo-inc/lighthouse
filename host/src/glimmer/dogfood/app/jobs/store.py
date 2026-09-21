# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, override

from glimmer.common import logging, pathlib_ext
from glimmer.dogfood.app import job as jobpkg
from glimmer.dogfood.common import store as storepkg


@dataclass(kw_only=True)
class Store(storepkg.collection.IStore[jobpkg.Job, str]):
    """Job store that saves and loads jobs from disk."""

    config_path: Final[Path]

    _log: logging.Logger = field(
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
        """NOTE: This method can be *very* slow since it has to load all of the job files, generally, the service level avoids it."""
        for id in self.list_ids():
            yield self.get(id)

    @override
    def list_ids(self):
        return [p.stem for p in self.jobs_path.glob("*.toml")]

    @override
    def get(self, id):
        path = self.path_to(id)

        if not path.exists():
            msg = f"job '{id}' does not exist, expected at '{path!s}'"
            raise storepkg.DoesNotExistError(msg)

        with path.open("r") as src:
            job = jobpkg.toml.decoder.decode_from(src)
            job.name = id
            return job

    @override
    def save(self, id, value):
        with self.path_to(value.name).open("w") as dst:
            jobpkg.toml.encoder.encode_to(value, dst)
        return value

    @override
    def delete(self, id):
        path = self.path_to(id)
        path.unlink(missing_ok=True)
