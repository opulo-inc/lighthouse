# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.dogfood2.app.job import IRepository


@dataclass(kw_only=True)
class SetupJobService:
    repo: Final[IRepository]

    def set_feeder_enabled(self, *, feeder_name: str, is_enabled: bool):
        self.repo.get().feeders[feeder_name].is_enabled = is_enabled
        self.repo.save()

    def set_feeder_part(self, *, feeder_name: str, part_name: str):
        self.repo.get().feeders[feeder_name].part = part_name
        self.repo.save()

    def set_feeder_pick_position(self, *, feeder_name: str, pick_position: Vec3):
        self.repo.get().feeders[feeder_name].pick_position = pick_position
        self.repo.save()

    def set_board_enabled(self, *, board_name: str, is_enabled: bool):
        self.repo.get().boards[board_name].is_enabled = is_enabled
        self.repo.save()

    def set_fiducial_enabled(self, *, board_name: str, fiducial_name: str, is_enabled: bool):
        self.repo.get().boards[board_name].fiducials[fiducial_name].is_enabled = is_enabled
        self.repo.save()

    def set_placement_enabled(self, *, board_name: str, placement_name: str, is_enabled: bool):
        self.repo.get().boards[board_name].placements[placement_name].is_enabled = is_enabled
        self.repo.save()
