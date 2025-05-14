# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import tomllib
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path
from typing import Protocol

import glimmer.app.settings
import glimmer.cameraio
import glimmer.machineio
import glimmer.pnp
import glimmer.pnp.job_config
from glimmer.common.geometry.vec2 import Vec2Like
from glimmer.common.geometry.vec3 import Vec3, Vec3Like


@dataclass
class DogfoodApp:
    lumen_factory: ILumenFactory
    settings_path: Path = Path("./dogfood-settings.toml")
    job_config_path: Path = Path("./dogfood-job.toml")
    feeders_config_path: Path = Path("./dogfood-feeders.toml")

    _settings: glimmer.app.settings.GlimmerSettings = field(default_factory=glimmer.app.settings.GlimmerSettings)
    _lumen: ILumen = field(init=False)
    _job_config: glimmer.pnp.job_config.JobConfig = field(init=False)
    _feeders_config: FeedersConfig = field(init=False)

    def run_once(self):
        self.load_settings()
        self.load_feeders_config()
        self.load_job_config()
        self.connect_to_machine()
        ...
        # Interactively setup the job
        # Interactively run preflight
        # Autonomously run the job
        ...
        self.disconnect_from_machine()

    def load_settings(self):
        self._settings = glimmer.app.settings.load_settings(self.settings_path)

    def connect_to_machine(self):
        """Connect to the machine and cameras."""
        self._lumen = self.lumen_factory(self._settings)
        self._lumen.connect()

    def disconnect_from_machine(self):
        self._lumen.disconnect()

    def setup_machine(self):
        """Run mechanical and visual homing."""
        self._lumen.pnp.home()
        self._lumen.pnp.calibrate_xy()

    def load_job_config(self):
        with self.job_config_path.open("rb") as fp:
            tomldata = tomllib.load(fp)
        self._job_config = glimmer.pnp.job_config.JobConfig.create_from_tomldata(tomldata)

    def get_job_config(self) -> glimmer.pnp.job_config.JobConfig:
        return self._job_config

    def set_job_board_enabled(self, *, board_name: str, enabled: bool):
        self._job_config.boards[board_name].is_enabled = enabled

    def set_job_board_placement_enabled(self, *, board_name: str, placement_reference: str, enabled: bool):
        self._job_config.boards[board_name].placements[placement_reference].is_enabled = enabled

    def load_feeders_config(self):
        with self.feeders_config_path.open("rb") as fp:
            tomldata = tomllib.load(fp)
        self._feeders_config = FeedersConfig.create_from_tomldata(tomldata)

    def get_feeders_config(self) -> FeedersConfig:
        return self._feeders_config

    def set_feeders_config_feeder_enabled(self, *, feeder_name: str, enabled: bool):
        self._feeders_config.feeders[feeder_name].is_enabled = enabled

    def set_feeders_config_feeder_part(self, *, feeder_name: str, part_name: str):
        self._feeders_config.feeders[feeder_name].part_name = part_name

    def start_preflight_workflow(self): ...

    def get_preflight_workflow_state(self): ...

    def handle_preflight_workflow_event(self, *, event: str): ...

    def jog_head(self, d_xy: Vec2Like):
        self._lumen.pnp.move_xy_relative(*d_xy, safe_z=True)

    def jog_left_nozzle(self, d_xyz: Vec3Like):
        d_xyz = Vec3(d_xyz)
        self._lumen.pnp.move_nozzle_xy_relative("left", *d_xyz.xy, safe_z=True)
        self._lumen.pnp.move_nozzle_z_relative("left", d_xyz.z)

    def jog_right_nozzle(self, d_xyz: Vec3Like):
        d_xyz = Vec3(d_xyz)
        self._lumen.pnp.move_nozzle_xy_relative("right", *d_xyz.xy, safe_z=True)
        self._lumen.pnp.move_nozzle_z_relative("right", d_xyz.z)

    def jog_feeder(self, feeder_name: str, dd: float): ...

    def get_visual_home_image(self): ...

    def get_nozzle_offset_image(self): ...

    def get_fiducial_image(self): ...

    def start_job(self): ...

    def cancel_job(self): ...

    def get_job_state(self): ...


class ILumen(Protocol):
    machineio: glimmer.machineio.IMachineIO
    cameraio: glimmer.cameraio.ICameraIO
    pnp: glimmer.pnp.PickAndPlace

    def connect(self): ...
    def disconnect(self): ...


type ILumenFactory = Callable[[glimmer.app.settings.GlimmerSettings], ILumen]


@dataclass
class FeedersConfig:
    feeders: dict[str, FeederConfig] = field(default_factory=dict)

    @classmethod
    def create_from_tomldata(cls, data: dict):
        inst = cls()

        for feeder_data in data.get("feeders", []):
            feeder = FeederConfig(**feeder_data)
            inst.feeders[feeder.name] = feeder

        return inst


@dataclass
class FeederConfig:
    name: str
    photon_address: int
    is_enabled: bool = True
    part_name: str | None = None
