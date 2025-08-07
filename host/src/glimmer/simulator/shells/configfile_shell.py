# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import pydantic
import tomlkit

from glimmer.common.geometry import Angle, AngleOrDegrees, TupleXYR, Vec2, Vec2Like, Vec3, Vec3Like
from glimmer.common.pathlib_ext import PathLikeOrStr
from glimmer.simulator.models import Camera, Lumen, Nozzle, PartInfo, Photon
from glimmer.simulator.simulator import Simulator


def load_config(simulator: Simulator, path: PathLikeOrStr, *, reset_first: bool = True) -> Config:
    config = Config.load(path)
    return apply_config(simulator, config, reset_first=reset_first)


def apply_config(simulator: Simulator, config: Config, *, reset_first: bool = True) -> Config:
    shell = ConfigFileShell(simulator_=simulator)
    shell.apply_config(config, reset_first=reset_first)
    return config


@dataclass(kw_only=True)
class ConfigFileShell:
    """A simple shell that loads a config file to setup various objects (boards, feeders, etc.) in the simulator."""

    simulator_: Simulator
    config_file_path: str = field(default="config.json")

    def load_config(self, path: PathLikeOrStr, *, reset_first: bool = True) -> Config:
        config = Config.load(path)
        self.apply_config(config, reset_first=reset_first)
        return config

    def apply_config(self, config: Config, *, reset_first: bool = True) -> None:
        if reset_first:
            self.simulator_.reset()

        lumen = self.simulator_.lumen

        if config.axis_limits_enabled is not None:
            lumen.axis_limits_enabled = config.axis_limits_enabled
        if config.nozzle_mark_circle is not None:
            lumen.nozzle_mark_circle = config.nozzle_mark_circle
        if config.vacuum_grab_enabled is not None:
            lumen.vacuum_grab_enabled = config.vacuum_grab_enabled
        if config.vacuum_grab_tolerance is not None:
            lumen.vacuum_grab_tolerance = config.vacuum_grab_tolerance
        if config.vacuum_drop_enabled is not None:
            lumen.vacuum_drop_enabled = config.vacuum_drop_enabled

        self._apply_nozzle_config(config.left_nozzle, lumen.left_nozzle)
        self._apply_nozzle_config(config.right_nozzle, lumen.right_nozzle)
        self._apply_camera_config(config.top_camera, lumen.top_camera)
        self._apply_camera_config(config.bottom_camera, lumen.bottom_camera)

        self._apply_feeder_config(config.photon_feeders, lumen.photon)
        self._apply_board_configs(config.boards, lumen)

    def _apply_nozzle_config(
        self,
        config: NozzleConfig | None,
        nozzle: Nozzle,
    ) -> None:
        if config is None:
            return
        if config.offset is not None:
            nozzle.offset = Vec2(config.offset)
        if config.runout_circle is not None:
            nozzle.runout_circle = config.runout_circle
        if config.runout_phase is not None:
            nozzle.runout_phase = config.runout_phase

    def _apply_camera_config(
        self,
        config: CameraConfig | None,
        camera: Camera,
    ) -> None:
        if config is None:
            return
        if config.pixels_per_mm is not None:
            camera.pixels_per_mm = config.pixels_per_mm
        if config.flip_y is not None:
            camera.flip_y = config.flip_y
        if config.settle_time is not None:
            camera.settle_time = config.settle_time
        if config.gamma is not None:
            camera.gamma = config.gamma
        if config.shot_noise is not None:
            camera.shot_noise = config.shot_noise
        if config.gaussian_noise is not None:
            camera.gaussian_noise = config.gaussian_noise
        if config.speckle_noise is not None:
            camera.speckle_noise = config.speckle_noise

    def _apply_feeder_config(self, configs: list[PhotonFeederConfig], photon: Photon) -> None:
        for feeder_config in configs:
            feeder = photon.feeders[feeder_config.address]
            feeder.present = feeder_config.present
            feeder.initialized = feeder_config.initialized
            feeder.part = PartInfo.load(feeder_config.part) if feeder_config.part else None
            if feeder_config.pick_xyz is not None:
                feeder.pick_xyz = Vec3(feeder_config.pick_xyz)
            feeder.part_rotation_in_tape = Angle(degrees=feeder_config.rotation_in_tape)
            feeder.tape_distance_needed_to_spawn_part = int(feeder_config.tape_pitch_mm * 10)

    def _apply_board_configs(self, configs: list[BoardConfig], lumen: Lumen) -> None:
        for board in configs:
            lumen.add_board(
                board.name,
                position=board.position,
                rotation=board.rotation,
            )


class Config(pydantic.BaseModel):
    axis_limits_enabled: bool | None = None
    nozzle_mark_circle: TupleXYR | None = None
    vacuum_grab_enabled: bool | None = None
    vacuum_grab_tolerance: float | None = None
    vacuum_drop_enabled: bool | None = None
    left_nozzle: NozzleConfig | None = None
    right_nozzle: NozzleConfig | None = None
    top_camera: CameraConfig | None = None
    bottom_camera: CameraConfig | None = None
    boards: list[BoardConfig] = pydantic.Field(default_factory=list)
    photon_feeders: list[PhotonFeederConfig] = pydantic.Field(default_factory=list)
    gcode: GCodeConfig = pydantic.Field(default_factory=lambda: GCodeConfig())

    @classmethod
    def load(cls, path: PathLikeOrStr) -> Config:
        path = Path(path)
        data = tomlkit.loads(path.read_text())
        return cls.create_from_tomldata(data)

    @classmethod
    def create_from_tomldata(cls, tomldata: tomlkit.TOMLDocument | dict[str, Any]) -> Config:
        # NOTE: Unwrap before handing over to pydantic, since it can barf at tomlkit's TOMLDocument type.
        if isinstance(tomldata, tomlkit.TOMLDocument):
            tomldata = tomldata.unwrap()
        return cls.model_validate(tomldata)


class GCodeConfig(pydantic.BaseModel):
    delay_enabled: bool = False
    reply_delay: float = 0
    move_delay_per_mm: float = 0
    move_delay_per_deg: float = 0


class NozzleConfig(pydantic.BaseModel):
    offset: Vec2Like | None = None
    runout_circle: TupleXYR | None = None
    runout_phase: float | None = None


class CameraConfig(pydantic.BaseModel):
    pixels_per_mm: float | None = None
    flip_y: bool | None = None
    settle_time: float | None = None
    gamma: float | None = None
    shot_noise: float | None = None
    gaussian_noise: float | None = None
    speckle_noise: float | None = None


class BoardConfig(pydantic.BaseModel):
    name: str
    position: Vec2Like = (0, 0)
    rotation: AngleOrDegrees = 0


class PhotonFeederConfig(pydantic.BaseModel):
    address: int
    present: bool = True
    initialized: bool = True
    pick_xyz: Vec3Like | None = None
    part: str | None = None
    rotation_in_tape: AngleOrDegrees = 0
    tape_pitch_mm: float = 4.0
