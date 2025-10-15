# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from glimmer.common.geometry import Vec3
from glimmer.dogfood.app.common.jogger.jogger import JoggerXYZ
from glimmer.dogfood.app.flight.types.placement import PartInfo

from .base_review import BaseReview
from .provider import IPickRobot
from .types.placement import PickedPlacement, PickFailedPlacement


@dataclass(kw_only=True)
class ReviewPick(BaseReview):
    placement: PickedPlacement | PickFailedPlacement

    robot: IPickRobot = field(init=False, repr=False)
    jogger: JoggerXYZ = field(init=False, repr=False)

    did_discard: bool = field(default=False, init=False, repr=False)
    did_adjust_position: bool = field(default=False, init=False, repr=False)

    def __post_init__(self):
        # TODO: Make provider easier to get to, or pass the robot in?
        self.robot = self.actions.provider.create_pick_robot(nozzle=self.nozzle)
        self.jogger = JoggerXYZ(name=f"{self.part.name}:pick", robot=self.robot)

    @property
    def part(self) -> PartInfo:
        return self.placement.info.part

    @property
    def nozzle(self) -> str:
        return self.part.nozzle

    @property
    def feeder_name(self) -> str:
        return self.placement.previous.feeder_name

    @property
    def original_pick_xyz(self) -> Vec3:
        return self.placement.previous.pick_xyz

    @override
    def pause_again(self):
        self.pause_points.set_placement_pause_point(
            board_name=self.placement.info.board_name,
            placement_name=self.placement.info.name,
            phase="pick",
        )

    def retry_feed_and_pick(self):
        self.actions.clear_feed(self.placement)
        self.resume_and_pause_again()

    def retry_pick(self):
        self.actions.clear_pick(self.placement)
        self.resume_and_pause_again()

    def discard(self):
        self.did_discard = True
        self.actions.discard(self.placement)
        self.move_to_pick_position()

    def move_to_pick_position(self):
        self.jogger.move(self.original_pick_xyz, save=True)

    def set_vacuum_enabled(self, *, enabled: bool):
        self.robot.set_vacuum_enabled(enabled=enabled)

    def adjust_position(self, xyz: Vec3):
        self.did_adjust_position = True
        self.jogger.move(xyz)

    def confirm_pick(self):
        self.did_adjust_position = False
        self.did_discard = False
        self.placement = self.actions.manual_pick(
            self.placement,
            self.jogger.position,
        )

    def cancel_placement(self):
        self.cancel_placement_(self.placement)
