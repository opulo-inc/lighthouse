# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app.preflight.preflight import Preflight
from glimmer.dogfood.app.preflight.types.boards import ConfirmedBoardSummary
from glimmer.dogfood.app.preflight.types.feeders import FeederSummary


class IProvider(Protocol):
    def move_to_park(self) -> None: ...
    def workplane_z(self) -> float: ...
    def move_nozzle_xyz(self, nozzle: str, xyz: Vec3): ...
    def move_head_xy(self, xy: Vec2): ...


@dataclass
class ReviewPreflight(ChangeNotifier):
    provider: IProvider
    preflight: Preflight

    boards: Mapping[str, ConfirmedBoardSummary] = field(init=False, repr=False)
    feeders: Mapping[str, FeederSummary] = field(init=False, repr=False)
    _completed: bool = field(init=False, default=False)

    def __post_init__(self):
        assert self.preflight.confirmed_boards is not None
        self.boards = {
            name: ConfirmedBoardSummary.create(board) for name, board in self.preflight.confirmed_boards.boards.items()
        }

        assert self.preflight.confirmed_feeders is not None
        self.feeders = {
            name: FeederSummary.create(feeder) for name, feeder in self.preflight.confirmed_feeders.feeders.items()
        }

    @property
    def completed(self) -> bool:
        return self._completed

    @notify_listeners
    def confirm(self):
        self._completed = True

    def move_to_park(self):
        self.provider.move_to_park()

    def move_nozzle_to_feeder(self, nozzle: str, feeder_name: str):
        feeder = self.feeders[feeder_name]
        xyz = feeder.position

        assert xyz is not None

        self.provider.move_nozzle_xyz(nozzle, xyz)

    def move_head_to_fiducial(self, board_name: str, fiducial_name: str):
        xy = self.boards[board_name].fiducials[fiducial_name].calculated_position

        self.provider.move_head_xy(xy)

    def move_nozzle_to_fiducial(self, nozzle: str, board_name: str, fiducial_name: str):
        xy = self.boards[board_name].fiducials[fiducial_name].calculated_position
        z = self.provider.workplane_z()
        xyz = Vec3(xy, z)

        self.provider.move_nozzle_xyz(nozzle, xyz)

    def move_head_to_placement(self, board_name: str, placement_name: str):
        xy = self.boards[board_name].placements[placement_name].calculated_position
        self.provider.move_head_xy(xy)

    def move_nozzle_to_placement(self, nozzle: str, board_name: str, placement_name: str):
        xy = self.boards[board_name].placements[placement_name].calculated_position
        z = self.provider.workplane_z() + 0.25
        xyz = Vec3(xy, z)

        self.provider.move_nozzle_xyz(nozzle, xyz)
