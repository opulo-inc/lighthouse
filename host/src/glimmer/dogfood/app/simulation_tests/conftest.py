# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import shutil
from collections.abc import AsyncGenerator
from dataclasses import dataclass
from pathlib import Path

import pytest
import pytest_asyncio

from glimmer.common import lifespan, resources
from glimmer.common.app_paths import AppPaths
from glimmer.dogfood import app as app_pkg
from glimmer.dogfood.app import rpc as app_rpc
from glimmer.dogfood.common import rpc, web
from glimmer.pnp import PickAndPlace
from glimmer.pnp.pnp_simulation import create_settings_from_simulator
from glimmer.simulator import BackgroundShell, CameraIOShell, MachineIOShell, Simulator
from glimmer.simulator import load_config as load_simulator_config


@pytest.fixture
def simulator(virtual_serial_simulator_shell: BackgroundShell) -> Simulator:
    simulator = virtual_serial_simulator_shell.simulator
    simulator.reset()
    return virtual_serial_simulator_shell.simulator


@pytest.fixture
def machineio(virtual_serial_simulator_machineio: MachineIOShell) -> MachineIOShell:
    return virtual_serial_simulator_machineio


@pytest.fixture
def app_paths(tmp_path: Path) -> AppPaths:
    return AppPaths.create_with_home(tmp_path, "glimmer", "test")


type ContextFixtureReturn = AsyncGenerator[Context]


@pytest_asyncio.fixture
async def context(
    app_paths: AppPaths,
    simulator: Simulator,
    machineio: MachineIOShell,
) -> ContextFixtureReturn:
    app = app_pkg.App(
        app_paths=app_paths,
        machineio_creator=lambda _: machineio,
        cameraio_creator=lambda _: CameraIOShell(simulator_=simulator),
        autoconfig_enabled=False,
    )

    # Updates the app's settings to match the simulator's configuration.
    with app.context() as svcs:
        settings = svcs.settings.get_full()
        settings.pnp = create_settings_from_simulator(simulator)
        settings.homing_fiducial_hunt_position = settings.pnp.homing_fiducial_position
        svcs.settings.save_and_apply_full(settings)

    web_ = web.Server(port=43924)
    rpc_ = rpc.Service.create_with_server(web_)

    with lifespan.Stack() as stack:
        stack.enter(app)
        stack.enter(web_)
        stack.enter(rpc_)

        app_rpc.setup(app, rpc_)

        async with rpc.create_http_test_client(web_, rpc_) as client:
            ctx = Context(
                simulator=simulator,
                machineio=machineio,
                app=app,
                rpc=rpc_,
                client=client,
            )

            yield ctx


@dataclass(frozen=True, repr=False, slots=True, kw_only=True)
class Context:
    simulator: Simulator
    machineio: MachineIOShell
    app: app_pkg.App
    rpc: rpc.Service
    client: rpc.TestClient

    @property
    def config_path(self) -> Path:
        return self.app.app_paths.config

    @property
    def pnp(self) -> PickAndPlace:
        return self.app.pnp

    def load_config(self, config_name: str):
        # copy is picky about existing directories
        shutil.rmtree(self.config_path, ignore_errors=True)
        config_path = resources.path(f"configs/{config_name}").copy(self.config_path)
        load_simulator_config(self.simulator, config_path / "simulator.toml")

        # Updates the app's settings to match the simulator's configuration.
        with self.app.context() as svcs:
            settings = svcs.settings.get_full()
            settings.pnp = create_settings_from_simulator(self.simulator)
            settings.homing_fiducial_hunt_position = settings.pnp.homing_fiducial_position
            svcs.settings.save_and_apply_full(settings)

        # Sanity checks to make sure the settings were applied.
        assert self.app.pnp.settings.top_camera.settle_time == 0
        assert self.app.pnp.settings.bottom_camera.settle_time == 0

    def setup_flight(self):
        self.app.testing__configure_state_as_ready_for_flight()
