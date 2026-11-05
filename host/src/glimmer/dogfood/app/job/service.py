# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.events import Emitter
from glimmer.dogfood.common import store

from .models import Job, Part

type IStore = store.singleton.IStore[Job]


@dataclass(kw_only=True, slots=True)
class Service:
    store: Final[IStore] = field(repr=False, default_factory=lambda: store.singleton.MemoryStore(Job(name="default")))

    on_changed: Final[Emitter[Job]] = field(repr=False, default_factory=Emitter)

    @classmethod
    def create_with_initial_job(cls, job: Job) -> Service:
        return cls(store=store.singleton.MemoryStore(job))

    def get(self) -> Job:
        return self.store.get()

    @contextmanager
    def _mut(self):
        job = self.get()
        yield job
        self.update(job)

    def update(self, job: Job):
        self.store.save(job)
        self.on_changed.emit(job)

    def update_part(self, part: Part):
        with self._mut() as job:
            job.parts[part.name] = part

    def set_board_enabled(self, *, board_name: str, is_enabled: bool):
        with self._mut() as job:
            job.boards[board_name].is_enabled = is_enabled

    def set_fiducial_enabled(self, *, board_name: str, fiducial_name: str, is_enabled: bool):
        with self._mut() as job:
            job.boards[board_name].fiducials[fiducial_name].is_enabled = is_enabled

    def set_placement_enabled(self, *, board_name: str, placement_name: str, is_enabled: bool):
        with self._mut() as job:
            job.boards[board_name].placements[placement_name].is_enabled = is_enabled
