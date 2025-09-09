# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Literal, SupportsFloat

from glimmer.common.geometry import AngleOrDegrees, Vec2, Vec2Like
from glimmer.common.geometry.vec3 import Vec3Like


@dataclass
class JobConfig:
    boards: dict[str, BoardConfig] = field(default_factory=dict)
    parts: dict[str, PartConfig] = field(default_factory=dict)
    feeders: dict[str, FeederConfig] = field(default_factory=dict)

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

        for feeder_data in data.get("feeders", []):
            feeder = FeederConfig(**feeder_data)
            inst.feeders[feeder.name] = feeder

        return inst

    @property
    def enabled_boards(self) -> dict[str, BoardConfig]:
        return {name: board for name, board in self.boards.items() if board.is_enabled}


@dataclass(kw_only=True, slots=True)
class BoardConfig:
    name: str = ""
    is_enabled: bool = True
    placements: dict[str, PlacementConfig] = field(default_factory=dict)
    fiducials: dict[str, FiducialConfig] = field(default_factory=dict)

    rough_position: Vec2Like | None = None
    rough_rotation: AngleOrDegrees | None = None


@dataclass(kw_only=True, slots=True)
class FiducialConfig:
    reference: str
    position: Vec2Like
    is_enabled: bool = True
    light_sensitivity: float = 0.5
    diameter: float = 1.0


@dataclass(kw_only=True, slots=True)
class PlacementConfig:
    reference: str
    value: str
    package: str | None
    position: Vec2Like
    rotation: AngleOrDegrees
    part: str | None
    is_enabled: bool = True

    @property
    def is_placeable(self) -> bool:
        return self.part is not None and self.is_enabled


@dataclass(kw_only=True, slots=True)
class PartConfig:
    name: str
    thickness: float
    size: Vec2Like | float
    nozzle: Literal["left", "right"] = "left"
    light_sensitivity: float = 0.5
    use_visual_align: bool = True

    @property
    def diameter(self):
        if isinstance(self.size, SupportsFloat):
            return self.size
        return max(self.size)


@dataclass(kw_only=True, slots=True)
class FeederConfig:
    name: str
    photon_address: int
    is_enabled: bool = True
    part_name: str | None = None
    pick_xyz: Vec3Like | None = None
    feed_distance_mm: int = 0
