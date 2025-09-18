# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.common.jogger import IRobotXY, IRobotXYZ
from glimmer.dogfood.app.preflight.preflight import Preflight
from glimmer.dogfood.app.preflight.types import ConfirmedBoard, ConfirmedFeeder


class IProvider(Protocol):
    def move_to_park(self) -> None: ...
    def workplane_z(self) -> float: ...
    def create_fiducial_xy_robot(self) -> IRobotXY: ...
    def create_feeder_pick_xyz_robot(self, nozzle: str) -> IRobotXYZ: ...


@dataclass
class ReviewPreflight(ChangeNotifier):
    provider: IProvider
    preflight: Preflight

    _completed: bool = field(init=False, default=False)

    @property
    def completed(self) -> bool:
        return self._completed

    @property
    def feeders(self) -> Mapping[str, ConfirmedFeeder]:
        if self.preflight.confirmed_feeders is None:
            return {}
        return self.preflight.confirmed_feeders.feeders

    @property
    def boards(self) -> Mapping[str, ConfirmedBoard]:
        if self.preflight.confirmed_boards is None:
            return {}
        return self.preflight.confirmed_boards.boards

    @notify_listeners
    def confirm(self):
        self._completed = True

    def move_to_park(self):
        self.provider.move_to_park()

    def move_nozzle_to_feeder(self, nozzle: str, feeder_name: str):
        feeder = self.feeders[feeder_name]
        xyz = feeder.position

        assert xyz is not None

        robot = self.provider.create_feeder_pick_xyz_robot(nozzle=nozzle)
        robot.move(xyz)

    def move_head_to_fiducial(self, board_name: str, fiducial_name: str):
        xy = self._get_fiducial_position(board_name=board_name, fiducial_name=fiducial_name)
        robot = self.provider.create_fiducial_xy_robot()
        robot.move(xy)

    def move_nozzle_to_fiducial(self, nozzle: str, board_name: str, fiducial_name: str):
        xy = self._get_fiducial_position(board_name=board_name, fiducial_name=fiducial_name)
        z = self.provider.workplane_z() + 1

        xyz = Vec3(xy, z)

        robot = self.provider.create_feeder_pick_xyz_robot(nozzle=nozzle)
        robot.move(xyz)

    def _get_fiducial_position(self, board_name: str, fiducial_name: str):
        board = self.boards[board_name]
        fiducial = board.posed.fiducials[fiducial_name]
        xy = fiducial.position
        return xy
