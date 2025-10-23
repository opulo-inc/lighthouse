# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable, Mapping
from dataclasses import dataclass, field, replace

from glimmer.common import itertools_ext
from glimmer.pnp.board_pose import BoardPose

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
