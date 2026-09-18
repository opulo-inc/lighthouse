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

type IStore = store.singleton.IStore[Job]


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[Job]]

    def get(self) -> Job: ...


@dataclass(kw_only=True)
class Service:
    store: Final[IStore]
    on_changed: Final[Emitter[Job]] = field(default_factory=Emitter)

    def get(self) -> Job:
        return self.store.get()

    @contextmanager
    def _mut(self):
        job = self.get()
        yield job
        self.save(job)

    def save(self, job: Job):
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
