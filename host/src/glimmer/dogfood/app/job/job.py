# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal

from glimmer.common.geometry import Angle
from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.placement_pose import PlacementPose


@dataclass(kw_only=True, slots=True)
class Job:
    parts: dict[str, Part] = field(default_factory=dict, repr=False)
    feeders: dict[str, Feeder] = field(default_factory=dict, repr=False)
    boards: dict[str, Board] = field(default_factory=dict, repr=False)


@dataclass(kw_only=True, slots=True)
class Part:
    name: str
    thickness: float
    size: Vec2
    nozzle: str = "left"
    light_sensitivity: float = 0.5
    rotation_in_tape: Angle = Angle()
    use_visual_align: bool = True


@dataclass(kw_only=True, slots=True)
class Feeder:
    name: str
    is_enabled: bool = True

    part: str | None = None
    pick_xyz: Vec3 | None = None
    feed_distance_mm: int = 0

    type: Literal["photon"] = "photon"
    photon_address: int = -1

    is_confirmed: bool = False

    @property
    def is_valid(self) -> bool:
        if not self.part:
            return False
        if self.type == "photon":  # noqa: SIM102
            if self.photon_address < 1:
                return False
        return True

    @property
    def is_ready(self) -> bool:
        if not self.is_enabled:
            return False
        if not self.is_valid:
            return False
        if not self.pick_xyz:
            return False
        if not self.is_confirmed:  # noqa: SIM103
            return False
        return True


@dataclass(kw_only=True, slots=True)
class Board:
    name: str
    is_enabled: bool = True

    pose: BoardPose = field(default_factory=BoardPose.create_empty)
    is_pose_current: bool = False

    fiducials: dict[str, Fiducial] = field(default_factory=dict, repr=False)
    placements: dict[str, Placement] = field(default_factory=dict, repr=False)

    @property
    def position(self) -> Vec2:
        return self.pose.world_position

    @property
    def rotation(self) -> Angle:
        return self.pose.world_rotation


@dataclass(kw_only=True, slots=True)
class Fiducial:
    board: Board
    name: str
    is_enabled: bool = True
    position: Vec2 = Vec2()
    light_sensitivity: float = 0.5
    diameter: float = 1.0

    @property
    def board_name(self) -> str:
        return self.board.name

    @property
    def pose(self) -> PlacementPose:
        return PlacementPose(
            name=self.name,
            local_position=self.position,
            local_rotation=Angle(),
            board_pose=self.board.pose,
        )


@dataclass(kw_only=True, slots=True)
class Placement:
    board: Board
    name: str
    is_enabled: bool = True
    part: str | None = None
    position: Vec2 = Vec2()
    rotation: Angle = Angle()

    # extra informational fields
    value: str | None = None
    package: str | None = None

    @property
    def board_name(self):
        return self.board.name

    @property
    def is_placeable(self) -> bool:
        return self.part is not None and self.is_enabled

    @property
    def pose(self) -> PlacementPose:
        return PlacementPose(
            name=self.name,
            local_position=self.position,
            local_rotation=self.rotation,
            board_pose=self.board.pose,
        )
