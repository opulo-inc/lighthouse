# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Final, override

from glimmer.common.geometry import Angle, Vec2
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.placement_pose import PlacementPose


@dataclass(kw_only=True, slots=True)
class Job:
    name: str = "default"
    parts: dict[str, Part] = field(default_factory=dict, repr=False)
    boards: dict[str, Board] = field(default_factory=dict, repr=False)

    @property
    def enabled_boards(self) -> Iterable[Board]:
        return filter(lambda b: b.is_enabled, self.boards.values())

    @property
    def placeable_placements(self) -> Iterable[Placement]:
        for board in self.enabled_boards:
            yield from board.placeable_placements

    @override
    def __repr__(self):
        return f"{self.__class__.__name__}(name={self.name}, parts=[{len(self.parts)}], boards=[{len(self.boards)}])"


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
