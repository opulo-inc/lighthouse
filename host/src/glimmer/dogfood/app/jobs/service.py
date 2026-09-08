# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.dogfood.app import job as jobpkg

from .store import IStore


@dataclass(kw_only=True)
class Service:
    store: Final[IStore]

    def list(self):
        with self.store.reader() as reader:
            return reader.list()

    def create(self, name: str) -> jobpkg.Job:
        return self.save(jobpkg.Job(name=name))

    def save(self, job: jobpkg.Job) -> jobpkg.Job:
        with self.store.writer() as writer:
            writer.save(job)
        return job

    def load(self, name: str) -> jobpkg.Job:
        with self.store.reader() as reader:
            return reader.get(name)

    def delete(self, name: str):
        with self.store.writer() as writer:
            writer.delete(name)

    def rename(self, name: str, new_name: str):
        with self.store.writer() as writer:
            job = writer.get(name)
            job.name = new_name
            writer.save(job)
            writer.delete(name)

        return job

    def duplicate(self, name: str, new_name: str):
        with self.store.writer() as writer:
            job = writer.get(name)
            job.name = new_name
            writer.save(job)

        return job
