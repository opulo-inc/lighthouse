# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.dogfood.common.datastore import IDatastore

from .models import Job


@dataclass(kw_only=True)
class Service:
    store: Final[IDatastore]

    def get(self) -> Job:
        with self.store.reader() as reader:
            return reader.get(Job)

    def set_feeder_enabled(self, *, feeder_name: str, is_enabled: bool):
        with self.store.writer() as session:
            job = session.get(Job)
            job.feeders[feeder_name].is_enabled = is_enabled
            session.save(job)

    def set_feeder_part(self, *, feeder_name: str, part_name: str):
        with self.store.writer() as session:
            job = session.get(Job)
            job.feeders[feeder_name].part = part_name
            session.save(job)

    def set_feeder_pick_position(self, *, feeder_name: str, pick_position: Vec3):
        with self.store.writer() as session:
            job = session.get(Job)
            job.feeders[feeder_name].pick_position = pick_position
            session.save(job)

    def set_board_enabled(self, *, board_name: str, is_enabled: bool):
        with self.store.writer() as session:
            job = session.get(Job)
            job.boards[board_name].is_enabled = is_enabled
            session.save(job)

    def set_fiducial_enabled(self, *, board_name: str, fiducial_name: str, is_enabled: bool):
        with self.store.writer() as session:
            job = session.get(Job)
            job.boards[board_name].fiducials[fiducial_name].is_enabled = is_enabled
            session.save(job)

    def set_placement_enabled(self, *, board_name: str, placement_name: str, is_enabled: bool):
        with self.store.writer() as session:
            job = session.get(Job)
            job.boards[board_name].placements[placement_name].is_enabled = is_enabled
            session.save(job)
