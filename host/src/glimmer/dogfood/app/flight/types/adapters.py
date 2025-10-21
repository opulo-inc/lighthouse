# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator, Mapping
from dataclasses import dataclass, field

import glimmer.dogfood.app.config
import glimmer.dogfood.app.preflight
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.placement_pose import PlacementPose

from .board import Board
from .placement import DetectionOptions, InitialPlacement, PartInfo, PlacementInfo


@dataclass(kw_only=True, slots=True)
class ConfigAdapter:
    config: glimmer.dogfood.app.config.JobConfig
    preflight: glimmer.dogfood.app.preflight.Preflight | None = None

    parts: Mapping[str, PartInfo] = field(init=False)

    def __post_init__(self):
        self.parts = {name: self.create_part_info(config) for name, config in self.config.parts.items()}

    @property
    def boards(self) -> Mapping[str, Board]:
        return {board.name: board for board in self.create_boards()}

    def create_boards(self) -> Generator[Board]:
        for board_config in self.config.enabled_boards.values():
            yield self.create_board(board_config=board_config)

    def create_board(
        self,
        *,
        board_config: glimmer.dogfood.app.config.BoardConfig,
    ) -> Board:
        if self.preflight is not None and self.preflight.confirmed_boards is not None:
            board_pose = self.preflight.confirmed_boards.boards[board_config.name].posed.pose
        else:
            board_pose = board_config.rough_pose

        placements: dict[str, InitialPlacement] = {}

        for placement_config in board_config.placeable_placements.values():
            placement = self.create_placement(
                placement_config=placement_config,
                board_name=board_config.name,
                board_pose=board_pose,
            )

            if placement is None:
                continue

            placements[placement.info.name] = placement

        return Board(name=board_config.name, placements=placements)

    def create_placement(
        self,
        *,
        placement_config: glimmer.dogfood.app.config.PlacementConfig,
        board_name: str,
        board_pose: BoardPose,
    ) -> InitialPlacement | None:
        if placement_config.part is None:
            return None

        part = self.parts[placement_config.part]

        pose = PlacementPose(
            name=placement_config.name,
            local_position=placement_config.position,
            local_rotation=placement_config.rotation,
            board_pose=board_pose,
        )

        return InitialPlacement(
            info=PlacementInfo(
                name=placement_config.name,
                board_name=board_name,
                part=part,
                pose=pose,
            )
        )

    def create_part_info(self, part_config: glimmer.dogfood.app.config.PartConfig):
        return PartInfo(
            name=part_config.name,
            nozzle=part_config.nozzle,
            thickness=part_config.thickness,
            detection_options=DetectionOptions(
                light_sensitivity=part_config.light_sensitivity,
                size=part_config.size,
            ),
            rotation_in_tape=part_config.rotation_in_tape,
        )
