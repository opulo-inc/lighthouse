# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace

from glimmer.common.geometry.angle import Angle
from glimmer.common.geometry.vec2 import Vec2
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.placement_pose import PlacementPose

from .fiducials import ConfirmedFiducial, Fiducial
from .placement import PlacementInfo


@dataclass(kw_only=True, frozen=True, slots=True)
class Boards:
    boards: Mapping[str, Board] = field(default_factory=dict)

    @property
    def has_pose_for_all_boards(self) -> bool:
        return any(board.has_pose for board in self.boards.values())

    def with_boards(self, boards: Iterable[Board]):
        return replace(self, boards={board.name: board for board in boards})

    def as_pending(self) -> PendingBoards:
        return PendingBoards(initial=self)


@dataclass(kw_only=True, frozen=True, slots=True)
class PendingBoards:
    initial: Boards
    boards: Mapping[str, ConfirmedBoard] = field(default_factory=dict)

    @property
    def has_confirmed_all_boards(self) -> bool:
        return set(self.boards.keys()) == set(self.initial.boards.keys())

    def add_confirmed_board(self, board: ConfirmedBoard):
        return replace(
            self,
            boards=dict(self.boards) | {board.name: board},
        )

    def as_confirmed(self) -> ConfirmedBoards:
        return ConfirmedBoards(initial=self.initial, boards=self.boards)


@dataclass(kw_only=True, frozen=True, slots=True)
class ConfirmedBoards:
    initial: Boards
    boards: Mapping[str, ConfirmedBoard]


@dataclass(kw_only=True, frozen=True, slots=True)
class Board:
    name: str
    rough_pose: BoardPose
    fiducials: dict[str, Fiducial]
    placements: dict[str, PlacementInfo]
    pose: BoardPose | None = None

    @property
    def has_pose(self) -> bool:
        return self.pose is None

    def as_pending(self) -> PendingBoard:
        return PendingBoard(
            initial=self,
        )

    def as_confirmed(self) -> ConfirmedBoard:
        return self.as_pending().as_posed(pose=self.pose or self.rough_pose).as_confirmed()


@dataclass(kw_only=True, frozen=True, slots=True)
class PendingBoard:
    initial: Board
    fiducials: Mapping[str, ConfirmedFiducial] = field(default_factory=dict)

    @property
    def name(self) -> str:
        return self.initial.name

    @property
    def has_confirmed_all_fiducials(self) -> bool:
        return set(self.fiducials.keys()) == set(self.initial.fiducials.keys())

    @property
    def can_calculate_pose(self) -> bool:
        return len(self.fiducials) >= 2

    def calculate_pose(self) -> BoardPose:
        if not self.can_calculate_pose:
            msg = "At least 2 fiducial measurements are required to calculate the board pose."
            raise ValueError(msg)

        board_positions = tuple(fid.initial.board_position for fid in self.fiducials.values())
        world_positions = tuple(fid.position for fid in self.fiducials.values())

        pose = BoardPose.create_from_corresponding_points(
            board_points=board_positions,
            world_points=world_positions,
        )

        # TODO: Check that the board pose makes physical sense - that is, the pose should only describe
        # translation and rotation and a *very* small amount of near-uniform scale. It shouldn't really have any skew
        # or perspective.

        return pose

    def add_confirmed_fiducial(self, fiducial: ConfirmedFiducial):
        return replace(
            self,
            fiducials=dict(self.fiducials) | {fiducial.initial.name: fiducial},
        )

    def as_posed(self, pose: BoardPose) -> PosedBoard:
        return PosedBoard(
            initial=self.initial,
            fiducials=self.fiducials,
            pose=pose,
        )

    def as_posed_with_calculated_pose(self) -> PosedBoard:
        return self.as_posed(pose=self.calculate_pose())


@dataclass(kw_only=True, frozen=True, slots=True)
class PosedBoard:
    initial: Board
    fiducials: Mapping[str, ConfirmedFiducial]
    pose: BoardPose

    @property
    def name(self) -> str:
        return self.initial.name

    def as_confirmed(self) -> ConfirmedBoard:
        return ConfirmedBoard(posed=self)


@dataclass(kw_only=True, frozen=True, slots=True)
class ConfirmedBoard:
    posed: PosedBoard

    @property
    def name(self) -> str:
        return self.posed.name


@dataclass(slots=True, kw_only=True, frozen=True)
class ConfirmedBoardSummary:
    @dataclass(slots=True, kw_only=True, frozen=True)
    class FiducialSummary:
        name: str
        board_position: Vec2
        measured_position: Vec2
        calculated_position: Vec2

        @classmethod
        def create(cls, info: ConfirmedFiducial, board_pose: BoardPose):
            pose = PlacementPose(
                name="",
                local_position=info.initial.board_position,
                local_rotation=Angle(),
                board_pose=board_pose,
            )
            return cls(
                name=info.name,
                board_position=info.initial.board_position,
                measured_position=info.position,
                calculated_position=pose.world_position,
            )

    @dataclass(slots=True, kw_only=True, frozen=True)
    class PlacementSummary:
        name: str
        part_name: str | None
        board_position: Vec2
        calculated_position: Vec2
        board_rotation: Angle
        calculated_rotation: Angle

        @classmethod
        def create(cls, info: PlacementInfo, board_pose: BoardPose):
            pose = PlacementPose(
                name="",
                local_position=info.position,
                local_rotation=info.rotation,
                board_pose=board_pose,
            )
            return cls(
                name=info.name,
                part_name=info.part_name,
                board_position=info.position,
                board_rotation=info.rotation,
                calculated_position=pose.world_position,
                calculated_rotation=pose.world_rotation,
            )

    name: str
    calculated_position: Vec2
    calculated_rotation: Angle
    fiducials: Mapping[str, FiducialSummary]
    placements: Mapping[str, PlacementSummary]

    @classmethod
    def create(cls, board: ConfirmedBoard):
        pose = board.posed.pose

        fiducials = {
            f.name: ConfirmedBoardSummary.FiducialSummary.create(f, board_pose=pose)
            for f in board.posed.fiducials.values()
        }

        placements = {
            p.name: ConfirmedBoardSummary.PlacementSummary.create(p, board_pose=pose)
            for p in board.posed.initial.placements.values()
        }

        return cls(
            name=board.name,
            calculated_position=pose.world_position,
            calculated_rotation=pose.world_rotation,
            fiducials=fiducials,
            placements=placements,
        )
