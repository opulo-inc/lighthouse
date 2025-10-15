# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

from glimmer.common import logging
from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.dogfood.app.config.job_config import JobConfig
from glimmer.dogfood.app.preflight.preflight import Preflight

from .types.adapters import ConfigAdapter
from .types.board import Board
from .types.placement import DetectionOptions, PartInfo, Placement, PlacementInfo, is_completed
from .types.placement_summary import get_placement_state_name


@dataclass(kw_only=True)
class Repository(ChangeNotifier):
    boards: Mapping[str, Board] = field(default_factory=dict)
    detection_options: Mapping[str, DetectionOptions] = field(default_factory=dict)

    log: logging.Logger = field(default_factory=lambda: logging.prefix("flight.repository"), init=False, repr=False)

    @classmethod
    def create(cls, *, job_config: JobConfig, preflight: Preflight | None = None):
        adapter = ConfigAdapter(config=job_config, preflight=preflight)
        return cls(boards=adapter.boards)

    @property
    def is_completed(self) -> bool:
        return self.current_board is None

    def get_board(self, board_name: str) -> Board:
        return self.boards[board_name]

    @notify_listeners
    def save_board(self, board: Board) -> Board:
        self.boards = dict(self.boards) | {board.name: board}
        return board

    def get_placement(self, board_name: str, placement_name: str) -> Placement:
        return self.boards[board_name].placements[placement_name]

    def save_placement[P: Placement](self, placement: P) -> P:
        board = self.boards[placement.info.board_name]
        board = board.with_placement(placement)
        self.save_board(board)

        self.log.success(
            "saved placement",
            board=placement.info.board_name,
            name=placement.info.name,
            state=get_placement_state_name(placement),
        )
        return placement

    def save_detection_options(self, part_name: str, detection_options: DetectionOptions) -> DetectionOptions:
        self.detection_options = dict(self.detection_options) | {part_name: detection_options}
        return detection_options

    def get_detection_options(self, src: Placement | PlacementInfo | PartInfo) -> DetectionOptions:
        match src:
            case PartInfo() as part_info:
                pass
            case PlacementInfo(part=part_info):
                pass
            case _:
                part_info = src.info.part

        return self.detection_options.get(part_info.name, part_info.detection_options)

    @property
    def current_board(self) -> Board | None:
        for board in self.boards.values():
            if not board.is_completed:
                return board
        return None

    @property
    def current_placement(self) -> Placement | None:
        board_and_placement = self.current_board_and_placement

        if board_and_placement is None:
            return None

        _, placement = board_and_placement
        return placement

    @property
    def current_board_and_placement(self) -> tuple[Board, Placement] | None:
        current_board = self.current_board
        if not current_board:
            return None

        for placement in current_board.placements.values():
            if not is_completed(placement):
                return current_board, placement

        return None

    def is_placement_same_as_current_placement(self, placement: Placement):
        current_placement = self.current_placement
        if current_placement is None:
            return False

        return current_placement.info == placement.info
