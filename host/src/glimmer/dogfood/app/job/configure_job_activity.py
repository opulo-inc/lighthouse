# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec3Like
from glimmer.dogfood.framework import BaseActivity, action

from .config_repository import ConfigRepository


@dataclass(kw_only=True)
class ConfigureJobActivity(BaseActivity):
    repository: ConfigRepository
    go_to_preflight: Callable[[], None]

    @property
    def job_config(self):
        return self.repository.get_job_config()

    @property
    def feeders_config(self):
        return self.repository.get_feeders_config()

    @property
    @override
    def state(self):
        return dict(
            job_config=self.job_config,
            feeders_config=self.feeders_config,
        )

    @action
    def set_board_enabled(self, *, board_name: str, enabled: bool):
        self.job_config.boards[board_name].is_enabled = enabled

    @action
    def set_fiducial_enabled(self, *, board_name: str, fiducial_name: str, enabled: bool):
        self.job_config.boards[board_name].fiducials[fiducial_name].is_enabled = enabled

    @action
    def set_placement_enabled(self, *, board_name: str, placement_reference: str, enabled: bool):
        self.job_config.boards[board_name].placements[placement_reference].is_enabled = enabled

    @action
    def set_feeder_enabled(self, *, feeder_name: str, enabled: bool):
        self.feeders_config.feeders[feeder_name].is_enabled = enabled

    @action
    def set_feeder_part(self, *, feeder_name: str, part_name: str):
        self.feeders_config.feeders[feeder_name].part_name = part_name

    @action
    def set_feeder_pick_xyz(self, *, feeder_name: str, pick_xyz: Vec3Like):
        self.feeders_config.feeders[feeder_name].pick_xyz = pick_xyz

    @action
    def start_preflight(self):
        self.go_to_preflight()
