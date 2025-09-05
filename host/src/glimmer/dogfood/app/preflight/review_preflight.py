# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import TYPE_CHECKING

from glimmer.common.geometry.vec3 import Vec3
from glimmer.dogfood.framework import ChangeNotifier
from glimmer.dogfood.framework.change_notifier import notify_listeners

from .check_board import Board
from .check_feeder import Feeder

if TYPE_CHECKING:
    from .preflight import Preflight


@dataclass
class ReviewPreflight(ChangeNotifier):
    preflight: Preflight

    _completed: bool = field(init=False, default=False)

    @property
    def completed(self) -> bool:
        return self._completed

    @property
    def feeders(self) -> Mapping[str, Feeder]:
        return self.preflight.feeders.confirmed_feeders

    @property
    def boards(self) -> Mapping[str, Board]:
        return self.preflight.boards.confirmed_boards

    @notify_listeners
    def confirm(self):
        self._completed = True

    def move_to_park(self):
        # TODO: This should be an explicit method on provider
        xy = self.preflight.provider.get_visual_home_fiducial().position
        robot = self.preflight.provider.create_fiducial_xy_robot()
        robot.move(xy)

    def move_nozzle_to_feeder(self, nozzle: str, feeder_name: str):
        feeder = self.feeders[feeder_name]
        xyz = feeder.position

        assert xyz is not None

        robot = self.preflight.provider.create_nozzle_xyz_robot(nozzle=nozzle)
        robot.move(xyz)

    def move_head_to_fiducial(self, board_name: str, fiducial_name: str):
        xy = self._get_fiducial_position(board_name=board_name, fiducial_name=fiducial_name)
        robot = self.preflight.provider.create_fiducial_xy_robot()
        robot.move(xy)

    def move_nozzle_to_fiducial(self, nozzle: str, board_name: str, fiducial_name: str):
        xy = self._get_fiducial_position(board_name=board_name, fiducial_name=fiducial_name)

        # TODO: This should be an explicit method on provider to grab the workplane z
        z = self.preflight.provider.get_primary_nozzle().reference_position.z

        xyz = Vec3(xy, z)

        robot = self.preflight.provider.create_nozzle_xyz_robot(nozzle=nozzle)
        robot.move(xyz)

    def _get_fiducial_position(self, board_name: str, fiducial_name: str):
        board = self.boards[board_name]
        fiducial = board.fiducials[fiducial_name]
        xy = fiducial.position
        return xy
