# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.config.job_config import JobConfig
from glimmer.dogfood.framework import BaseActivity, action


@dataclass(kw_only=True)
class SetupJobActivity(BaseActivity):
    job_config: JobConfig

    @property
    @override
    def state(self):
        return dict(
            config=self.job_config,
        )

    @action
    def set_board_enabled(self, *, board_name: str, enabled: bool):
        self.job_config.boards[board_name].is_enabled = enabled

    @action
    def set_fiducial_enabled(self, *, board_name: str, fiducial_name: str, enabled: bool):
        self.job_config.boards[board_name].fiducials[fiducial_name].is_enabled = enabled

    @action
    def set_placement_enabled(self, *, board_name: str, placement_name: str, enabled: bool):
        self.job_config.boards[board_name].placements[placement_name].is_enabled = enabled

    @action
    def set_feeder_enabled(self, *, feeder_name: str, enabled: bool):
        self.job_config.feeders[feeder_name].is_enabled = enabled

    @action
    def set_feeder_part(self, *, feeder_name: str, part_name: str):
        self.job_config.feeders[feeder_name].part_name = part_name

    @action
    def set_feeder_pick_xyz(self, *, feeder_name: str, pick_xyz: Vec3):
        self.job_config.feeders[feeder_name].pick_xyz = Vec3(pick_xyz)

    @action
    def start_preflight(self):
        self.context.pop_activity(value="preflight")

    @action
    def start_flight(self):
        self.context.pop_activity(value="flight")
