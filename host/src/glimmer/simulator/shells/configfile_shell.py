# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Any

import pydantic
import tomlkit

from glimmer.common import logging
from glimmer.common.geometry import Angle, AngleOrDegrees, TupleXYR, Vec2, Vec2Like, Vec3, Vec3Like
from glimmer.common.pathlib_ext import PathLikeOrStr
from glimmer.simulator.models import Camera, Lumen, Nozzle, PartDefinition, Photon
from glimmer.simulator.simulator import Simulator

if TYPE_CHECKING:
    from .gcode_shell import GCodeShell


def load_config(simulator: Simulator, path: PathLikeOrStr = "simulator.toml", *, reset_first: bool = True) -> Config:
    config = Config.load(path)
    config.apply(simulator, reset_first=reset_first)
    return config


log = logging.named("simulator.config")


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
    gcode: GCodeConfig = pydantic.Field(default_factory=lambda: GCodeConfig())  # noqa: PLW0108 - lambda to avoid circular reference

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

        if "simulator" in tomldata:
            tomldata = tomldata["simulator"]

        return cls.model_validate(tomldata)

    def apply(self, simulator: Simulator, *, reset_first: bool = True) -> None:
        if reset_first:
            simulator.reset()

        lumen = simulator.lumen

        if self.axis_limits_enabled is not None:
            lumen.axis_limits_enabled = self.axis_limits_enabled
        if self.nozzle_mark_circle is not None:
            lumen.nozzle_mark_circle = self.nozzle_mark_circle
        if self.vacuum_grab_enabled is not None:
            lumen.vacuum_grab_enabled = self.vacuum_grab_enabled
        if self.vacuum_grab_tolerance is not None:
            lumen.vacuum_grab_tolerance = self.vacuum_grab_tolerance
        if self.vacuum_drop_enabled is not None:
            lumen.vacuum_drop_enabled = self.vacuum_drop_enabled

        if self.left_nozzle is not None:
            self.left_nozzle.apply(lumen.left_nozzle)
        if self.right_nozzle is not None:
            self.right_nozzle.apply(lumen.right_nozzle)
        if self.top_camera is not None:
            self.top_camera.apply(lumen.top_camera)
        if self.bottom_camera is not None:
            self.bottom_camera.apply(lumen.bottom_camera)

        for feeder in self.photon_feeders:
            feeder.apply(lumen.photon)
            log.debug(f"loaded config for photon feeder {feeder.address} ({feeder.part})")

        for board in self.boards:
            board.apply(lumen)
            log.debug(f"loaded config for board {board.name} @ {board.position}, {board.rotation::sh}")


class GCodeConfig(pydantic.BaseModel):
    delay_enabled: bool = False
    reply_delay: float = 0
    move_delay_per_mm: float = 0
    move_delay_per_deg: float = 0

    def apply(self, shell: GCodeShell):
        shell.delay_enabled = True
        shell.reply_delay = self.reply_delay
        shell.move_delay_per_mm = self.move_delay_per_mm
        shell.move_delay_per_deg = self.move_delay_per_deg


class NozzleConfig(pydantic.BaseModel):
    offset: Vec2Like | None = None
    runout_circle: TupleXYR | None = None
    runout_phase: float | None = None

    def apply(
        self,
        nozzle: Nozzle,
    ) -> None:
        if self.offset is not None:
            nozzle.offset = Vec2(self.offset)
        if self.runout_circle is not None:
            nozzle.runout_circle = self.runout_circle
        if self.runout_phase is not None:
            nozzle.runout_phase = self.runout_phase


class CameraConfig(pydantic.BaseModel):
    pixels_per_mm: float | None = None
    flip_y: bool | None = None
    settle_time: float | None = None
    gamma: float | None = None
    shot_noise: float | None = None
    gaussian_noise: float | None = None
    speckle_noise: float | None = None

    def apply(
        self,
        camera: Camera,
    ) -> None:
        if self.pixels_per_mm is not None:
            camera.pixels_per_mm = self.pixels_per_mm
        if self.flip_y is not None:
            camera.flip_y = self.flip_y
        if self.settle_time is not None:
            camera.settle_time = self.settle_time
        if self.gamma is not None:
            camera.gamma = self.gamma
        if self.shot_noise is not None:
            camera.shot_noise = self.shot_noise
        if self.gaussian_noise is not None:
            camera.gaussian_noise = self.gaussian_noise
        if self.speckle_noise is not None:
            camera.speckle_noise = self.speckle_noise


class BoardConfig(pydantic.BaseModel):
    definition: str
    name: str | None = None
    position: Vec2Like = (0, 0)
    rotation: AngleOrDegrees = 0

    def apply(self, lumen: Lumen):
        lumen.add_board(
            definition=self.definition,
            name=self.name,
            position=self.position,
            rotation=self.rotation,
        )


class PhotonFeederConfig(pydantic.BaseModel):
    address: int
    present: bool = True
    initialized: bool = True
    pick_xyz: Vec3Like | None = None
    rotation: AngleOrDegrees = 0
    part: str | None = None
    part_rotation_in_tape: AngleOrDegrees = 0
    tape_pitch_mm: float = 4.0

    def apply(self, photon: Photon) -> None:
        feeder = photon.feeders[self.address]
        feeder.present = self.present
        feeder.initialized = self.initialized
        feeder.part = PartDefinition.load(self.part) if self.part else None
        if self.pick_xyz is not None:
            feeder.pick_xyz = Vec3(self.pick_xyz)
        feeder.rotation = Angle(degrees=self.rotation)
        feeder.part_rotation_in_tape = Angle(degrees=self.part_rotation_in_tape)
        feeder.tape_distance_needed_to_spawn_part = int(self.tape_pitch_mm * 10)
