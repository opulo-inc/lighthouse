# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import copy
import tomllib
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Final, Literal

from glimmer.common import app_paths, logging
from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.pnp.board_pose import BoardPose

_log = logging.bind(prefix="job-config")
_default_config_root: Final[Path] = app_paths.config() / "dogfood"

# TODO: This datamodel is ideal for Pydantic, since it should be exclusively used for loading/saving data from file.


@dataclass
class JobConfig:
    boards: dict[str, BoardConfig] = field(default_factory=dict)
    parts: dict[str, PartConfig] = field(default_factory=dict)
    feeders: dict[str, FeederConfig] = field(default_factory=dict)

    @classmethod
    def load(cls, config_path: Path | None = None):
        # NOTE: load (and eventually save) are implemented here in the model itself. This is fine for a single config
        # setup like dogfood, but in the future when we have multiple configs it will probably make sense to create a
        # ConfigRepository.

        if config_path is None:
            config_path = _default_config_root / "job.toml"

        if config_path.is_dir():
            config_path /= "job.toml"

        _log.info(f"loading from {config_path}")

        if not config_path.exists():
            msg = f"configuration file not found at {config_path}"
            _log.error(msg)
            raise FileNotFoundError(msg)

        with config_path.open("rb") as fp:
            tomldata = tomllib.load(fp)

        config = cls.create_from_tomldata(tomldata)

        _log.success(f"loaded from {config_path}")

        return config

    @classmethod
    def create_from_tomldata(cls, data: dict[str, Any]):
        inst = cls()

        for part_data in data.get("parts", []):
            part = PartConfig.create_from_tomldata(part_data)
            inst.parts[part.name] = part

        for board_data in data.get("boards", []):
            board = BoardConfig.create_from_tomldata(board_data)
            inst.boards[board.name] = board

        # TODO: HACK: This is not a great way to do board instances, but it works for now.
        for n, board_instance_data in enumerate(data.get("board_instances", [])):
            reference_data = None

            for board_data in data["boards"]:
                if board_data["name"] == board_instance_data["instance_of"]:
                    reference_data = board_data
                    break

            assert reference_data is not None
            board_data = copy.deepcopy(reference_data)

            board_instance_data.setdefault("name", f"{board_data['name']}-{n + 1}")
            board_data.update(board_instance_data)

            board = BoardConfig.create_from_tomldata(board_data)

            inst.boards[board.name] = board

        for feeder_data in data.get("feeders", []):
            feeder = FeederConfig.create_from_tomldata(feeder_data)
            inst.feeders[feeder.name] = feeder

        return inst

    @property
    def enabled_boards(self) -> dict[str, BoardConfig]:
        return {name: board for name, board in self.boards.items() if board.is_enabled}

    @property
    def enabled_feeders(self) -> dict[str, FeederConfig]:
        return {name: feeder for name, feeder in self.feeders.items() if feeder.is_enabled}


@dataclass(kw_only=True, slots=True)
class BoardConfig:
    name: str = ""
    is_enabled: bool = True
    placements: dict[str, PlacementConfig] = field(default_factory=dict)
    fiducials: dict[str, FiducialConfig] = field(default_factory=dict)
    rough_position: Vec2 | None = None
    rough_rotation: Angle | None = None

    @classmethod
    def create_from_tomldata(cls, data: dict[str, Any]) -> BoardConfig:
        placements = {}
        for placement_data in data.get("placements", []):
            placement = PlacementConfig.create_from_tomldata(placement_data)
            placements[placement.name] = placement

        fiducials = {}
        for fiducial_data in data.get("fiducials", []):
            fiducial = FiducialConfig.create_from_tomldata(fiducial_data)
            fiducials[fiducial.name] = fiducial

        match data.get("rough_position"):
            case None as rough_position:
                pass
            case [float(), float()] | [int(), int()] as xy:
                rough_position = Vec2(xy)
            case _ as value:
                msg = f"expected [float, float] or None, got {value!r}"
                raise ValueError(msg)

        match data.get("rough_rotation"):
            case None as rough_rotation:
                pass
            case float() | int() as deg:
                rough_rotation = Angle(degrees=deg)
            case _ as value:
                msg = f"expected float or None, got {value!r}"
                raise ValueError(msg)

        board = BoardConfig(
            name=data.get("name", ""),
            is_enabled=data.get("is_enabled", True),
            placements=placements,
            fiducials=fiducials,
            rough_position=rough_position,
            rough_rotation=rough_rotation,
        )

        return board

    @property
    def rough_pose(self) -> BoardPose:
        position = self.rough_position or Vec2()
        rotation = self.rough_rotation or Angle()
        return BoardPose.create_from_position_and_rotation(position=position, rotation=rotation)

    @property
    def enabled_fiducials(self) -> dict[str, FiducialConfig]:
        return {name: fiducial for name, fiducial in self.fiducials.items() if fiducial.is_enabled}

    @property
    def enabled_placements(self) -> dict[str, PlacementConfig]:
        return {name: placement for name, placement in self.placements.items() if placement.is_enabled}

    @property
    def placeable_placements(self) -> dict[str, PlacementConfig]:
        return {name: placement for name, placement in self.placements.items() if placement.is_placeable}


@dataclass(kw_only=True, slots=True)
class FiducialConfig:
    name: str
    position: Vec2
    is_enabled: bool = True
    light_sensitivity: float = 0.5
    diameter: float = 1.0

    @classmethod
    def create_from_tomldata(cls, data: dict[str, Any]) -> FiducialConfig:
        return cls(
            name=data.get("name") or data.get("reference") or "",
            position=Vec2(data["position"]),
            is_enabled=data.get("is_enabled", True),
            light_sensitivity=data.get("light_sensitivity", 0.5),
            diameter=data.get("diameter", 1.0),
        )


@dataclass(kw_only=True, slots=True)
class PlacementConfig:
    name: str
    value: str
    package: str | None
    position: Vec2
    rotation: Angle
    part: str | None
    is_enabled: bool = True

    @property
    def is_placeable(self) -> bool:
        return self.part is not None and self.is_enabled

    @classmethod
    def create_from_tomldata(cls, data: dict[str, Any]) -> PlacementConfig:
        return cls(
            name=data.get("name") or data.get("reference") or "",
            value=data["value"],
            package=data.get("package", ""),
            position=Vec2(data["position"]),
            rotation=Angle(degrees=data["rotation"]),
            part=data.get("part"),
            is_enabled=data.get("is_enabled", True),
        )


@dataclass(kw_only=True, slots=True)
class PartConfig:
    name: str
    thickness: float
    size: Vec2 | float
    nozzle: Literal["left", "right"] = "left"
    light_sensitivity: float = 0.5
    use_visual_align: bool = True
    rotation_in_tape: Angle = Angle()

    @property
    def diameter(self) -> float:
        if isinstance(self.size, Vec2):
            return max(self.size)
        return self.size

    @classmethod
    def create_from_tomldata(cls, data: dict[str, Any]) -> PartConfig:
        match data["size"]:
            case float() | int() as size:
                pass
            case [float(), float()] | [int(), int()] as xy:
                size = Vec2(xy)
            case _ as value:
                msg = f"expected float or [float, float], got {value!r}"
                raise ValueError(msg)

        return cls(
            name=data["name"],
            thickness=data["thickness"],
            size=size,
            nozzle=data.get("nozzle", "left"),
            light_sensitivity=data.get("light_sensitivity", 0.5),
            use_visual_align=data.get("use_visual_align", True),
            rotation_in_tape=Angle(degrees=data.get("rotation_in_tape", 0)),
        )


@dataclass(kw_only=True, slots=True)
class FeederConfig:
    name: str
    photon_address: int
    is_enabled: bool = True
    part_name: str | None = None
    pick_xyz: Vec3 | None = None
    feed_distance_mm: int = 0

    @classmethod
    def create_from_tomldata(cls, data: dict[str, Any]) -> FeederConfig:
        match data.get("pick_xyz"):
            case [float(), float(), float()] | [int(), int(), int()] as xyz:
                pick_xyz = Vec3(xyz)
            case None as pick_xyz:
                pass
            case _ as value:
                msg = f"expected None or [float, float, float], got {value!r}"
                raise ValueError(msg)

        return cls(
            name=data["name"],
            photon_address=data["photon_address"],
            is_enabled=data.get("is_enabled", True),
            part_name=data.get("part_name"),
            pick_xyz=pick_xyz,
            feed_distance_mm=data.get("feed_distance_mm", 0),
        )
