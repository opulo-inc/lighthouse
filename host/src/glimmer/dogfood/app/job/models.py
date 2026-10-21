# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import ClassVar, Final, override

from glimmer.common.geometry import Angle
from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.placement_pose import PlacementPose


@dataclass(kw_only=True, slots=True)
class Job:
    name: str = "default"
    parts: dict[str, Part] = field(default_factory=dict, repr=False)
    feeders: dict[str, Feeder] = field(default_factory=dict, repr=False)
    boards: dict[str, Board] = field(default_factory=dict, repr=False)

    @property
    def enabled_boards(self) -> Iterable[Board]:
        return filter(lambda b: b.is_enabled, self.boards.values())

    @property
    def placeable_placements(self) -> Iterable[Placement]:
        for board in self.enabled_boards:
            yield from board.placeable_placements

    @property
    def enabled_feeders(self) -> Iterable[Feeder]:
        return filter(lambda f: f.is_enabled, self.feeders.values())

    @property
    def feeders_for_preflight(self) -> Iterable[Feeder]:
        return filter(lambda f: f.is_ready_for_preflight, self.feeders.values())

    @property
    def feeders_for_flight(self) -> Iterable[Feeder]:
        return filter(lambda f: f.is_ready_for_preflight, self.feeders.values())

    def feeder_for_part(self, part_name: str) -> Feeder | None:
        for feeder in self.feeders.values():
            if feeder.part == part_name:
                return feeder
        return None

    @override
    def __repr__(self):
        return f"{self.__class__.__name__}(name={self.name}, parts=[{len(self.parts)}], feeders=[{len(self.feeders)}], boards=[{len(self.boards)}])"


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
class Board:
    job: Final[Job]
    name: Final[str]

    instance_of: Final[str | None] = None
    """If this board is an instance of another board, the name of that board.

    This supports multiple instances of the same board with different poses.

    NOTE: TODO: This is currently just a field used by storage to keep track of which boards are instances when
    serializing, there is no domain-level logic that enforces that instance_of actually points to a valid board or that
    boards with the same instance_of have the same placements/fiducials, and there's no effort to de-duplicate
    placements or fiducials between instances.
    """

    is_enabled: bool = True

    pose: BoardPose = field(default_factory=BoardPose.create_empty)
    is_pose_confirmed: bool = False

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

    @property
    def fiducials_for_preflight(self) -> Iterable[Fiducial]:
        return filter(lambda f: f.is_enabled, self.fiducials.values())

    @property
    def is_ready_for_flight(self) -> bool:
        return self.is_pose_confirmed

    def calculate_pose(self) -> BoardPose:
        """Calculates the board's position based on fiducial locations.

        NOTE: Does not set `pose`, just calculates!"""
        world = []
        local = []

        for fid in self.fiducials_for_preflight:
            world.append(fid.confirmed_position or fid.pose.world_position)
            local.append(fid.position)

        return BoardPose.create_from_corresponding_points(
            world_points=world,
            board_points=local,
        )


@dataclass(kw_only=True, slots=True)
class Fiducial:
    board: Final[Board]
    name: Final[str]

    is_enabled: bool = True

    position: Vec2 = Vec2()
    """board (local) position of the fiducial"""

    light_sensitivity: float = 0.5
    diameter: float = 1.0
    margin: float = 0.25

    confirmed_position: Vec2 | None = None
    """operator-confirmed world position of the fiducial"""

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

    @property
    def is_ready_for_flight(self) -> bool:
        return self.confirmed_position is not None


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

    @property
    def nozzle(self) -> str | None:
        if (part := self.resolved_part) is None:
            return None
        return part.nozzle


@dataclass(kw_only=True, slots=True)
class BaseFeeder:
    type: ClassVar[str] = "unknown"

    job: Final[Job]
    name: Final[str]
    part: str | None = None

    position: Vec3 | None = None
    rotation: Angle = Angle()

    is_enabled: bool = True
    is_initialized: bool = False
    """True if this has been initialized. For photon feeders, this means that the feeder is physically present and the
    machine can talk to it"""
    is_confirmed: bool = False
    """True if the operator has checked this feeder"""

    def __post_init__(self):
        self.job.feeders[self.name] = self

    @property
    def initial_part_rotation(self) -> Angle:
        """The initial rotation of the part as it is fed, calculated from the feeder's rotation and the part's rotation in tape."""
        return self.rotation + self.rotation_in_tape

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
        """True if the feeder has valid enough configuration to be initialized."""
        return False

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
        if not self.is_initialized:
            return False
        if self.position is None:  # noqa: SIM103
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
class PhotonFeeder(BaseFeeder):
    type: ClassVar[str] = "photon"

    feed_distance_mm: int = 0
    photon_address: int = -1

    @property
    @override
    def has_valid_config(self) -> bool:
        if self.photon_address < 1:
            return False
        return super().has_valid_config


@dataclass(kw_only=True, slots=True)
class DogtreatFeeder(BaseFeeder):
    type: ClassVar[str] = "dogtreat"


@dataclass(kw_only=True, slots=True)
class StripFeeder(BaseFeeder):
    type: ClassVar[str] = "strip"

    step_distance: Vec2 | None = None
    total: int = 0

    count: int = 0

    @property
    @override
    def is_confirmable(self) -> bool:
        return super().is_confirmable and self.step_distance is not None and self.total > 0


@dataclass(kw_only=True, slots=True)
class TrayFeeder(BaseFeeder):
    type: ClassVar[str] = "tray"

    minor_step_distance: Vec2 | None = None
    major_step_distance: Vec2 | None = None
    stride: int = 0
    total: int = 0

    count: int = 0

    @property
    @override
    def is_confirmable(self) -> bool:
        return (
            super().is_confirmable
            and self.minor_step_distance is not None
            and self.major_step_distance is not None
            and self.stride > 0
            and self.total > 0
        )


type Feeder = BaseFeeder | PhotonFeeder | DogtreatFeeder | StripFeeder | TrayFeeder
