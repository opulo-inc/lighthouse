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
from glimmer.common.geometry import Vec2Like, Vec3, Vec3Like

from .config import FeedersConfig


@dataclass
class DogfoodApp:
    lumen_factory: ILumenFactory
    settings_path: Path = Path("./dogfood-settings.toml")
    job_config_path: Path = Path("./dogfood-job.toml")
    feeders_config_path: Path = Path("./dogfood-feeders.toml")

    # TODO: We're re-using Settings from the main app, which is kind of gross. If these settings make sense in various
    # contexts (Glimmer, Leash, Dogfood, etc.), they should probably be moved to a common location. If not, each context
    # should have its own settings class. This ties in the naming for `ILumen` as well.
    _settings: glimmer.app.settings.GlimmerSettings = field(default_factory=glimmer.app.settings.GlimmerSettings)
    _lumen: ILumen = field(init=False)
    _job_config: glimmer.pnp.job_config.JobConfig = field(init=False)
    _feeders_config: FeedersConfig = field(init=False)

    def run_once(self):
        self.startup()
        ...
        # Interactively setup the job
        # Interactively run preflight
        # Autonomously run the job
        ...
        self._shutdown_disconnect_from_machine()

    # STARTUP PHASE

    def startup(self):
        """Load settings and configs, connect to the machine."""
        self._startup_load_settings()
        self._startup_load_configs()
        self._startup_connect_to_machine()

    def _startup_load_settings(self):
        self._settings = glimmer.app.settings.load_settings(self.settings_path)

    def _startup_load_configs(self):
        self._startup_load_feeders_config()
        self._startup_load_job_config()

    def _startup_load_feeders_config(self):
        with self.feeders_config_path.open("rb") as fp:
            tomldata = tomllib.load(fp)
        self._feeders_config = FeedersConfig.create_from_tomldata(tomldata)

    def _startup_load_job_config(self):
        with self.job_config_path.open("rb") as fp:
            tomldata = tomllib.load(fp)
        self._job_config = glimmer.pnp.job_config.JobConfig.create_from_tomldata(tomldata)

    def _startup_connect_to_machine(self):
        # NOTE: Dogfood connects to the machine immediately on startup, which is different from the main app and leash.
        # this means the machine (or simulator) must be connected before starting the app. This is done to keep
        # Dogfood's complexity low.
        self._lumen = self.lumen_factory(self._settings)
        self._lumen.connect()

    # SHUTDOWN PHASE

    def shutdown(self):
        self._shutdown_disconnect_from_machine()

    def _shutdown_disconnect_from_machine(self):
        self._lumen.disconnect()

    # PREFLIGHT PHASE

    def get_job_config(self) -> glimmer.pnp.job_config.JobConfig:
        return self._job_config

    def set_job_board_enabled(self, *, board_name: str, enabled: bool):
        self._job_config.boards[board_name].is_enabled = enabled

    def set_job_board_placement_enabled(self, *, board_name: str, placement_reference: str, enabled: bool):
        self._job_config.boards[board_name].placements[placement_reference].is_enabled = enabled

    def get_feeders_config(self) -> FeedersConfig:
        return self._feeders_config

    def set_feeders_config_feeder_enabled(self, *, feeder_name: str, enabled: bool):
        self._feeders_config.feeders[feeder_name].is_enabled = enabled

    def set_feeders_config_feeder_part(self, *, feeder_name: str, part_name: str):
        self._feeders_config.feeders[feeder_name].part_name = part_name

    def set_feeders_config_feeder_pick_xyz(self, *, feeder_name: str, pick_xyz: Vec3Like):
        self._feeders_config.feeders[feeder_name].pick_xyz = pick_xyz

    def start_preflight_workflow(self): ...

    def get_preflight_workflow_state(self): ...

    def handle_preflight_workflow_event(self, *, event: str): ...

    def home_machine(self):
        """Run mechanical and visual homing."""
        self._lumen.pnp.home()
        self._lumen.pnp.calibrate_xy()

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

    # RUNNING PHASE

    def start_job(self): ...

    def cancel_job(self): ...

    def get_job_state(self): ...


class ILumen(Protocol):
    # TODO: Naming is hard. I don't love just naming this "Lumen", but it works okay for now. This is essentially a
    # service locator or container. Having this interface makes it easier to test the app by using the simulator or
    # stub implementations.
    machineio: glimmer.machineio.IMachineIO
    cameraio: glimmer.cameraio.ICameraIO
    pnp: glimmer.pnp.PickAndPlace

    def connect(self): ...
    def disconnect(self): ...


type ILumenFactory = Callable[[glimmer.app.settings.GlimmerSettings], ILumen]
