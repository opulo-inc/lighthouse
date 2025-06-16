# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import ClassVar, override

from glimmer.common.geometry import Vec3Like
from glimmer.dogfood.core.activity import IActivity

from .activity_context import ActivityContext


@dataclass
class DefaultActivity(IActivity):
    name: ClassVar[str] = "default"
    context: ActivityContext

    @override
    def enter(self) -> None:
        pass

    @override
    def exit(self) -> None:
        pass

    @property
    def _config(self):
        return self.context.job.config

    def set_board_enabled(self, *, board_name: str, enabled: bool):
        self._config.job.boards[board_name].is_enabled = enabled
        self.context.on_state_changed.fire()

    def set_fiducial_enabled(self, *, board_name: str, fiducial_name: str, enabled: bool):
        self._config.job.boards[board_name].fiducials[fiducial_name].is_enabled = enabled
        self.context.on_state_changed.fire()

    def set_placement_enabled(self, *, board_name: str, placement_reference: str, enabled: bool):
        self._config.job.boards[board_name].placements[placement_reference].is_enabled = enabled
        self.context.on_state_changed.fire()

    def set_feeder_enabled(self, *, feeder_name: str, enabled: bool):
        self._config.feeders.feeders[feeder_name].is_enabled = enabled
        self.context.on_state_changed.fire()

    def set_feeder_part(self, *, feeder_name: str, part_name: str):
        self._config.feeders.feeders[feeder_name].part_name = part_name
        self.context.on_state_changed.fire()

    def set_feeder_pick_xyz(self, *, feeder_name: str, pick_xyz: Vec3Like):
        self._config.feeders.feeders[feeder_name].pick_xyz = pick_xyz
        self.context.on_state_changed.fire()

    def start_preflight(self) -> None:
        self.context.activity_manager.change_activity("preflight")
