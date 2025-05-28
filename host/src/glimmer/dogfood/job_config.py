# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, SupportsFloat

from glimmer.common.geometry import AngleOrDegrees, Vec2, Vec2Like
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.placement_info import PlacementInfo
from glimmer.pnp.placement_pose import PlacementPose


@dataclass
class JobConfig:
    boards: dict[str, BoardConfig] = field(default_factory=dict)
    parts: dict[str, PartConfig] = field(default_factory=dict)

    use_visual_home: bool = True
    use_visual_nozzle_calibration: bool = True

    @classmethod
    def create_from_tomldata(cls, data: dict):
        inst = cls()

        for part_data in data.get("parts", []):
            part = PartConfig(**part_data)
            inst.parts[part.name] = part

        for board_data in data.get("boards", []):
            placements = {}
            for placement_data in board_data.pop("placements", []):
                placement = PlacementConfig(
                    info=PlacementInfo(
                        reference=placement_data["reference"],
                        value=placement_data["value"],
                        package=placement_data.get("package", ""),
                        position=Vec2(placement_data["position"]),
                        rotation=placement_data["rotation"],
                        side=placement_data.get("side", "top"),
                    ),
                    part=placement_data.get("part"),
                    is_enabled=placement_data.get("is_enabled", True),
                    is_fiducial=placement_data.get("is_fiducial", False),
                )
                placements[placement.info.reference] = placement

            board = BoardConfig(placements=placements, **board_data)
            inst.boards[board.name] = board

        return inst

    def enabled_boards(self) -> dict[str, BoardConfig]:
        return {name: board for name, board in self.boards.items() if board.is_enabled}


@dataclass
class BoardConfig:
    name: str = ""
    is_enabled: bool = True
    placements: dict[str, PlacementConfig] = field(default_factory=dict)
    rough_position: Vec2Like | None = None
    rough_rotation: AngleOrDegrees | None = None

    use_visual_positioning: bool = True

    def fiducials(self) -> list[PlacementConfig]:
        return [p for p in self.placements.values() if p.is_fiducial]

    def rough_pose(self) -> BoardPose:
        assert self.rough_position is not None
        assert self.rough_rotation is not None
        return BoardPose.create_from_position_and_rotation(position=self.rough_position, rotation=self.rough_rotation)

    def fiducial_rough_pose(self, fiducial_reference: str) -> PlacementPose:
        rough_board_pose = self.rough_pose()
        fiducial_placement = self.placements[fiducial_reference]
        return PlacementPose(fiducial_placement.info, board_pose=rough_board_pose)

    def placeable_placements(self) -> dict[str, PlacementConfig]:
        return {ref: p for ref, p in self.placements.items() if p.is_placeable()}

    def placeable_infos_and_parts(self) -> list[tuple[str, PlacementInfo]]:
        return [
            (p.part, p.info)
            for p in self.placeable_placements().values()
            if p.part
            is not None  # NOTE: This part isn't strictly required, but the type checker doesn't know part can't be None.
        ]


@dataclass
class PlacementConfig:
    info: PlacementInfo
    part: str | None
    is_enabled: bool = True
    is_fiducial: bool = False

    @property
    def reference(self) -> str:
        return self.info.reference

    def is_placeable(self) -> bool:
        return self.part is not None and self.is_enabled and not self.is_fiducial


@dataclass
class PartConfig:
    name: str
    thickness: float
    size: Vec2Like | float
    light_sensitivity: float = 0.5
    use_visual_align: bool = True
    nozzle: Literal["left", "right"] = "left"

    def diameter(self):
        if isinstance(self.size, SupportsFloat):
            return self.size
        return max(self.size)
