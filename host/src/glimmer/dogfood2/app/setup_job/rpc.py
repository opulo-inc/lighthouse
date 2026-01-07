# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.dogfood2.app.job import IRepository
from glimmer.dogfood2.app.job import rpc_schema as s
from glimmer.dogfood2.common.rpc import controller, method


@controller(prefix="setup_job")
@dataclass(kw_only=True, slots=True, frozen=True)
class SetupJobRPC:
    repository: Final[IRepository]

    @method
    def set_board_enabled(self, *, board_name: str, enabled: bool) -> s.Board:
        job = self.repository.get()
        board = job.boards[board_name]
        board.is_enabled = enabled
        self.repository.save()
        return s.Board.from_model(board)

    @method
    def set_fiducial_enabled(self, *, board_name: str, fiducial_name: str, enabled: bool) -> s.Fiducial:
        job = self.repository.get()
        fiducial = job.boards[board_name].fiducials[fiducial_name]
        fiducial.is_enabled = enabled
        self.repository.save()
        return s.Fiducial.from_model(fiducial)

    @method
    def set_placement_enabled(self, *, board_name: str, placement_name: str, enabled: bool) -> s.Placement:
        job = self.repository.get()
        placement = job.boards[board_name].placements[placement_name]
        placement.is_enabled = enabled
        self.repository.save()
        return s.Placement.from_model(placement)

    @method
    def set_feeder_enabled(self, *, feeder_name: str, enabled: bool) -> s.Feeder:
        job = self.repository.get()
        feeder = job.feeders[feeder_name]
        feeder.is_enabled = enabled
        self.repository.save()
        return s.Feeder.from_model(feeder)

    @method
    def set_feeder_part(self, *, feeder_name: str, part_name: str) -> s.Feeder:
        job = self.repository.get()
        feeder = job.feeders[feeder_name]
        feeder.part = part_name
        self.repository.save()
        return s.Feeder.from_model(feeder)

    @method
    def set_feeder_pick_xyz(self, *, feeder_name: str, pick_xyz: Vec3) -> s.Feeder:
        job = self.repository.get()
        feeder = job.feeders[feeder_name]
        feeder.pick_position = pick_xyz
        self.repository.save()
        return s.Feeder.from_model(feeder)
