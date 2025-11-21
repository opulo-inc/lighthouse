# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Final, Literal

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

    @property
    def enabled_boards(self) -> Iterable[Board]:
        return filter(lambda b: b.is_enabled, self.boards.values())

    @property
    def enabled_feeders(self) -> Iterable[Feeder]:
        return filter(lambda f: f.is_enabled, self.feeders.values())

    @property
    def feeders_for_preflight(self) -> Iterable[Feeder]:
        return filter(lambda f: f.is_ready_for_preflight, self.feeders.values())

    @property
    def feeders_for_flight(self) -> Iterable[Feeder]:
        return filter(lambda f: f.is_ready_for_preflight, self.feeders.values())


@dataclass(kw_only=True, slots=True)
class Part:
    job: Job

    name: str
    thickness: float
    size: Vec2
    nozzle: str = "left"
    light_sensitivity: float = 0.5
    rotation_in_tape: Angle = Angle()
    use_visual_align: bool = True

    def __post_init__(self):
        self.job.parts[self.name] = self


@dataclass(kw_only=True, slots=True)
class Feeder:
    job: Final[Job]
    name: Final[str]

    part: str | None = None
    pick_xyz: Vec3 | None = None
    feed_distance_mm: int = 0

    type: Literal["photon"] = "photon"
    photon_address: int = -1

    is_enabled: bool = True

    is_initialized: bool = False
    """True if this has been initialized. For photon feeders, this means that the feeder is physically present and the
    machine can talk to it"""

    is_confirmed: bool = False
    """True if the operator has checked this feeder"""

    def __post_init__(self):
        self.job.feeders[self.name] = self

    @property
    def resolved_part(self) -> Part | None:
        if self.part is None:
            return None
        return self.job.parts.get(self.part)

    @property
    def nozzle(self) -> str:
        if part := self.resolved_part:
            return part.nozzle
        return "left"

    @property
    def rotation_in_tape(self) -> Angle:
        if part := self.resolved_part:
            return part.rotation_in_tape
        return Angle()

    @property
    def has_valid_config(self) -> bool:
        """True if the feeder has valid enough configuration to be initialized, for photon feeders, this means having
        a valid address. For other feeders, this may be a no-op or use some other validation."""
        if self.type == "photon":  # noqa: SIM102
            if self.photon_address < 1:
                return False
        return True

    @property
    def is_ready_for_preflight(self) -> bool:
        """True if ready to be checked during preflight - it must at least have a part assigned, though it may not have pick_xyz assigned yet."""
        if not self.is_enabled:
            return False
        if not self.has_valid_config:
            return False
        if not self.resolved_part:  # noqa: SIM103
            return False
        return True

    @property
    def is_confirmable(self) -> bool:
        """True if the feeder is all set to go and can be confirmed by the operator."""
        if not self.is_ready_for_preflight:
            return False
        if not self.pick_xyz:
            return False
        if not self.is_initialized:  # noqa: SIM103
            return False
        return True

    @property
    def is_ready_for_flight(self) -> bool:
        """True if the feeder is completely ready to be used during flight to feed parts and has been confirmed by the operator"""
        if not self.is_confirmable:
            return False
        if not self.is_confirmed:  # noqa: SIM103
            return False
        return True


@dataclass(kw_only=True, slots=True)
class Board:
    job: Final[Job]
    name: Final[str]

    is_enabled: bool = True

    pose: BoardPose = field(default_factory=BoardPose.create_empty)
    is_pose_current: bool = False

    fiducials: dict[str, Fiducial] = field(default_factory=dict, repr=False)
    placements: dict[str, Placement] = field(default_factory=dict, repr=False)

    def __post_init__(self):
        self.job.boards[self.name] = self

    @property
    def position(self) -> Vec2:
        return self.pose.world_position

    @property
    def rotation(self) -> Angle:
        return self.pose.world_rotation

    @property
    def placeable_placements(self) -> Iterable[Placement]:
        return filter(lambda p: p.is_placeable, self.placements.values())


@dataclass(kw_only=True, slots=True)
class Fiducial:
    board: Final[Board]
    name: Final[str]

    is_enabled: bool = True
    position: Vec2 = Vec2()
    light_sensitivity: float = 0.5
    diameter: float = 1.0

    def __post_init__(self):
        self.board.fiducials[self.name] = self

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
    board: Final[Board]
    name: Final[str]

    is_enabled: bool = True
    part: str | None = None
    position: Vec2 = Vec2()
    rotation: Angle = Angle()

    # extra informational fields
    value: str | None = None
    package: str | None = None

    def __post_init__(self):
        self.board.placements[self.name] = self

    @property
    def is_placeable(self) -> bool:
        return self.resolved_part is not None and self.is_enabled

    @property
    def pose(self) -> PlacementPose:
        return PlacementPose(
            name=self.name,
            local_position=self.position,
            local_rotation=self.rotation,
            board_pose=self.board.pose,
        )

    @property
    def resolved_part(self) -> Part | None:
        if self.part is None:
            return None
        return self.board.job.parts.get(self.part)
