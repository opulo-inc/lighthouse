# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final, Protocol

from glimmer.common.events import Emitter
from glimmer.common.geometry import Vec3
from glimmer.dogfood.common import store as storepkg

from .models import IReader, IWriter, Job


class RO(Protocol):
    job: Final[IReader]


class RW(Protocol):
    job: Final[IWriter]


class IDatastore(storepkg.IDatastore[RO, RW], Protocol):
    pass


@dataclass(kw_only=True, slots=True, frozen=True)
class SavedEvent:
    job: Job


@dataclass(kw_only=True)
class Service:
    datastore: Final[IDatastore]
    on_saved: Final[Emitter[SavedEvent]] = field(default_factory=Emitter)

    def get(self) -> Job:
        with self.datastore.ro() as ds:
            return ds.job.get()

    @contextmanager
    def _mut(self):
        with self.datastore.rw() as ds:
            job = ds.job.get()
            yield job
            ds.job.save(job)
            self.on_saved.emit(SavedEvent(job=job))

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
