# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, SupportsFloat

from glimmer.common.geometry import Angle, AngleOrDegrees, Vec2, Vec2Like
from glimmer.pnp.board_pose import BoardPose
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
                    reference=placement_data["reference"],
                    value=placement_data["value"],
                    package=placement_data.get("package", ""),
                    position=Vec2(placement_data["position"]),
                    rotation=placement_data["rotation"],
                    part=placement_data.get("part"),
                    is_enabled=placement_data.get("is_enabled", True),
                )
                placements[placement.reference] = placement

            fiducials = {}
            for fiducial_data in board_data.pop("fiducials", []):
                fiducial = FiducialConfig(
                    reference=fiducial_data["reference"],
                    position=Vec2(fiducial_data["position"]),
                    is_enabled=fiducial_data.get("is_enabled", True),
                    light_sensitivity=fiducial_data.get("light_sensitivity", 0.5),
                    diameter=fiducial_data.get("diameter", 1.0),
                )
                fiducials[fiducial.reference] = fiducial

            board = BoardConfig(placements=placements, fiducials=fiducials, **board_data)
            inst.boards[board.name] = board

        return inst

    def enabled_boards(self) -> dict[str, BoardConfig]:
        return {name: board for name, board in self.boards.items() if board.is_enabled}


@dataclass
class BoardConfig:
    name: str = ""
    is_enabled: bool = True
    placements: dict[str, PlacementConfig] = field(default_factory=dict)
    fiducials: dict[str, FiducialConfig] = field(default_factory=dict)

    rough_position: Vec2Like | None = None
    rough_rotation: AngleOrDegrees | None = None

    use_visual_positioning: bool = True

    def rough_pose(self) -> BoardPose:
        assert self.rough_position is not None
        assert self.rough_rotation is not None
        return BoardPose.create_from_position_and_rotation(position=self.rough_position, rotation=self.rough_rotation)

    def fiducial_rough_pose(self, fiducial_reference: str) -> PlacementPose:
        rough_board_pose = self.rough_pose()
        fiducial_placement = self.fiducials[fiducial_reference]
        return fiducial_placement.local_pose().with_board_pose(board_pose=rough_board_pose)

    def placeable_placements(self) -> dict[str, PlacementConfig]:
        return {ref: p for ref, p in self.placements.items() if p.is_placeable()}


@dataclass(kw_only=True)
class FiducialConfig:
    reference: str
    position: Vec2Like
    is_enabled: bool = True
    light_sensitivity: float = 0.5
    diameter: float = 1.0

    def local_pose(self) -> PlacementPose:
        return PlacementPose(
            reference=self.reference,
            local_position=Vec2(self.position),
            local_rotation=Angle(degrees=0),
        )


@dataclass(kw_only=True)
class PlacementConfig:
    reference: str
    value: str
    package: str | None
    position: Vec2Like
    rotation: AngleOrDegrees
    part: str | None
    is_enabled: bool = True

    def is_placeable(self) -> bool:
        return self.part is not None and self.is_enabled

    def local_pose(self) -> PlacementPose:
        return PlacementPose(
            reference=self.reference,
            local_position=Vec2(self.position),
            local_rotation=Angle(degrees=self.rotation),
        )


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
