# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator, Callable
from contextlib import AbstractAsyncContextManager, asynccontextmanager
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


@pytest.fixture
def create_context(
    app_paths: AppPaths,
    simulator: Simulator,
    machineio: MachineIOShell,
) -> CreateContextFixture:

    @asynccontextmanager
    async def factory(config_name: str):
        app_paths.config.rmdir()  # copy is picky about existing directories
        config_path = resources.path(f"configs/{config_name}").copy(app_paths.config)

        load_simulator_config(simulator, config_path / "simulator.toml")

        app = app_pkg.App(
            app_paths=app_paths,
            machineio_creator=lambda _: machineio,
            cameraio_creator=lambda _: CameraIOShell(simulator_=simulator),
        )

        # Updates the app's settings to match the simulator's configuration.
        with app.context() as svcs:
            settings = svcs.settings.get_full()
            settings.pnp = create_settings_from_simulator(simulator)
            svcs.settings.save_full(settings)
            svcs.settings.apply_full(settings)

        # Sanity checks to make sure the settings were applied.
        assert app.pnp.settings.top_camera.settle_time == 0
        assert app.pnp.settings.bottom_camera.settle_time == 0

        web_ = web.Server(port=43924)
        rpc_ = rpc.Service.create_with_server(web_)

        with lifespan.Stack() as stack:
            stack.enter(app)
            stack.enter(web_)
            stack.enter(rpc_)

            app_rpc.setup(app, rpc_)

            app.load_job("job")

            async with rpc.create_http_test_client(web_, rpc_) as client:
                yield Context(
                    config_path=config_path,
                    simulator=simulator,
                    machineio=machineio,
                    app=app,
                    rpc=rpc_,
                    client=client,
                )

    return factory


type CreateContextFixture = Callable[[str], AbstractAsyncContextManager[Context]]


@dataclass(frozen=True, repr=False, slots=True, kw_only=True)
class Context:
    config_path: Path
    simulator: Simulator
    machineio: MachineIOShell
    app: app_pkg.App
    rpc: rpc.Service
    client: rpc.TestClient

    def setup_flight(self):
        self.app.testing__configure_state_as_ready_for_flight()

    @property
    def pnp(self) -> PickAndPlace:
        return self.app.pnp


@pytest_asyncio.fixture
async def context(create_context: CreateContextFixture) -> AsyncGenerator[Context]:
    async with create_context("ring-light-two") as ctx:
        yield ctx


@pytest_asyncio.fixture
async def app(context: Context) -> app_pkg.App:
    return context.app


@pytest.fixture
def pnp(app: app_pkg.App) -> PickAndPlace:
    return app.pnp


@pytest_asyncio.fixture
async def client(context: Context) -> rpc.TestClient:
    return context.client
