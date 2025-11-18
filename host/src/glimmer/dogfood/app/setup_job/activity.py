# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, override

from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.job import IRepository
from glimmer.dogfood.framework import BaseActivity, action

from . import schema


@dataclass(kw_only=True)
class SetupJobActivity(BaseActivity):
    repository: Final[IRepository]

    @override
    def on_start(self):
        self.repository.add_listener(self.notify_listeners)

    @override
    def on_stop(self) -> None:
        self.repository.remove_listener(self.notify_listeners)

    @property
    @override
    def state(self) -> schema.Job:
        return schema.Job.from_model(self.repository.get())

    @action
    def set_board_enabled(self, *, board_name: str, enabled: bool):
        job = self.repository.get()
        job.boards[board_name].is_enabled = enabled
        self.repository.save(job)

    @action
    def set_fiducial_enabled(self, *, board_name: str, fiducial_name: str, enabled: bool):
        job = self.repository.get()
        job.boards[board_name].fiducials[fiducial_name].is_enabled = enabled
        self.repository.save(job)

    @action
    def set_placement_enabled(self, *, board_name: str, placement_name: str, enabled: bool):
        job = self.repository.get()
        job.boards[board_name].placements[placement_name].is_enabled = enabled
        self.repository.save(job)

    @action
    def set_feeder_enabled(self, *, feeder_name: str, enabled: bool):
        job = self.repository.get()
        job.feeders[feeder_name].is_enabled = enabled
        self.repository.save(job)

    @action
    def set_feeder_part(self, *, feeder_name: str, part_name: str):
        job = self.repository.get()
        job.feeders[feeder_name].part = part_name
        self.repository.save(job)

    @action
    def set_feeder_pick_xyz(self, *, feeder_name: str, pick_xyz: Vec3):
        job = self.repository.get()
        job.feeders[feeder_name].pick_xyz = pick_xyz
        self.repository.save(job)

    @action
    def start_preflight(self):
        self.context.pop_activity(value="preflight")

    @action
    def start_flight(self):
        self.context.pop_activity(value="flight")
