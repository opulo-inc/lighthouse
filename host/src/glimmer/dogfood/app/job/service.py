# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.common.geometry import Vec3
from glimmer.dogfood.common import store

from .models import Job
from .persistence import IPersistence, NullPersistence

type IStore = store.singleton.IStore[Job]


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Job]]

    def get(self) -> Job: ...


@dataclass(kw_only=True, slots=True)
class Service:
    """Current job service.

    Jobs are persisted to disk, but to avoid thrashing the disk with frequent writes and wasting cycles encoding data,
    this services uses a separate in memory `store` and `persistence`. This means that changes are first made in
    memory and only saved to disk when explicitly requested.

    Typically, `persistence` is provided by `jobs.Service`.
    """

    store: Final[IStore] = field(repr=False, default_factory=lambda: store.singleton.MemoryStore(Job(name="default")))
    persistence: Final[IPersistence] = field(repr=False, default_factory=NullPersistence)

    on_changed: Final[Emitter[Job]] = field(repr=False, default_factory=Emitter)

    @classmethod
    def create_with_initial_job(cls, job: Job, **kwargs) -> Service:
        return cls(store=store.singleton.MemoryStore(job), **kwargs)

    def load(self, name: str) -> Job:
        job = self.persistence.load(name)
        self.update(job)
        return job

    def reload(self) -> Job:
        name = self.get().name
        return self.load(name)

    def save(self):
        self.persistence.save(self.get())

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

    def set_feeder_enabled(self, *, feeder_name: str, is_enabled: bool):
        with self._mut() as job:
            job.feeders[feeder_name].is_enabled = is_enabled

    def set_feeder_part(self, *, feeder_name: str, part_name: str):
        with self._mut() as job:
            job.feeders[feeder_name].part = part_name

    def set_feeder_pick_position(self, *, feeder_name: str, pick_position: Vec3):
        with self._mut() as job:
            job.feeders[feeder_name].pick_position = pick_position

    def set_board_enabled(self, *, board_name: str, is_enabled: bool):
        with self._mut() as job:
            job.boards[board_name].is_enabled = is_enabled

    def set_fiducial_enabled(self, *, board_name: str, fiducial_name: str, is_enabled: bool):
        with self._mut() as job:
            job.boards[board_name].fiducials[fiducial_name].is_enabled = is_enabled

    def set_placement_enabled(self, *, board_name: str, placement_name: str, is_enabled: bool):
        with self._mut() as job:
            job.boards[board_name].placements[placement_name].is_enabled = is_enabled
