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

from glimmer.common import resources
from glimmer.dogfood import app as app_pkg
from glimmer.dogfood.app import rpc as app_rpc
from glimmer.dogfood.common import lifespan, rpc, web
from glimmer.pnp import PickAndPlace
from glimmer.pnp.pnp_simulation import create_settings_from_simulator
from glimmer.simulator import BackgroundShell, CameraIOShell, MachineIOShell, Simulator
from glimmer.simulator import load_config as load_simulator_config


@pytest.fixture
def config_path(tmp_path: Path) -> Path:
    return resources.copy(
        resources.path("configs/ring-light-two"),
        tmp_path,
    )


@pytest.fixture
def simulator(virtual_serial_simulator_shell: BackgroundShell, config_path: Path) -> Simulator:
    simulator = virtual_serial_simulator_shell.simulator
    simulator.reset()
    return virtual_serial_simulator_shell.simulator


@pytest.fixture
def machineio(virtual_serial_simulator_machineio: MachineIOShell) -> MachineIOShell:
    return virtual_serial_simulator_machineio


@pytest.fixture
def pnp(simulator: Simulator, machineio: MachineIOShell) -> PickAndPlace:
    cameraio = CameraIOShell(simulator_=simulator)

    pnp = PickAndPlace(
        motion=machineio.motion(),
        cameraio=cameraio,
        settings=create_settings_from_simulator(simulator),
    )

    assert pnp.settings.top_camera.settle_time == 0
    assert pnp.settings.bottom_camera.settle_time == 0
    return pnp


@pytest.fixture
def create_context(
    tmp_path: Path,
    simulator: Simulator,
    machineio: MachineIOShell,
    pnp: PickAndPlace,
) -> CreateContextFixture:

    @asynccontextmanager
    async def factory(config_name: str):
        config_path = resources.copy(
            resources.path(f"configs/{config_name}"),
            tmp_path,
        )

        load_simulator_config(simulator, config_path / "simulator.toml")

        settings = app_pkg.Settings(
            config_path=config_path,
            state_path=tmp_path / "state",
        )

        app = app_pkg.App.create_with_services(
            settings=settings,
            machineio=machineio,
            cameraio=CameraIOShell(simulator_=simulator),
            pnp=pnp,
        )
        web_ = web.Server(port=43924)
        rpc_ = rpc.Service.create_with_server(web_)

        with lifespan.Stack() as stack:
            stack.enter(app)
            stack.enter(web_)
            stack.enter(rpc_)

            app_rpc.setup(app, rpc_)

            async with rpc.create_http_test_client(web_, rpc_) as client:
                yield Context(
                    config_path=config_path,
                    simulator=simulator,
                    machineio=machineio,
                    pnp=pnp,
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
    pnp: PickAndPlace
    app: app_pkg.App
    rpc: rpc.Service
    client: rpc.TestClient

    def setup_flight(self):
        # Initialize all feeders
        self.app.feeders.initialize_feeders()

        with self.app.datastore.session() as s:
            for feeder in s.job.feeders.values():
                feeder.is_confirmed = True

            s.save_job()

        # Setup pnp state
        self.pnp.set_homed()
        self.pnp.set_xy_calibrated()


@pytest_asyncio.fixture
async def context(create_context: CreateContextFixture) -> AsyncGenerator[Context]:
    async with create_context("ring-light-two") as ctx:
        yield ctx


@pytest_asyncio.fixture
async def app(context: Context) -> app_pkg.App:
    return context.app


@pytest_asyncio.fixture
async def client(context: Context) -> rpc.TestClient:
    return context.client
