# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from pathlib import Path

import pytest

from glimmer.common import resources
from glimmer.dogfood import app as app_pkg
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.lifespan import lifespan
from glimmer.pnp import PickAndPlace
from glimmer.pnp.pnp_simulation import create_settings_from_simulator
from glimmer.simulator import BackgroundShell, CameraIOShell, MachineIOShell, Simulator


@pytest.fixture
def simulator(virtual_serial_simulator_shell: BackgroundShell) -> Simulator:
    simulator = virtual_serial_simulator_shell.simulator
    simulator.reset()
    simulator.lumen.add_board(definition="ring-light", position=(300, 200), rotation=0)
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
def config_path(tmp_path: Path) -> Path:
    return resources.copy(
        resources.path("configs/ring-light-two"),
        tmp_path,
    )


@pytest.fixture
def app(
    simulator: Simulator,
    machineio: MachineIOShell,
    pnp: PickAndPlace,
    config_path: Path,
) -> Generator[app_pkg.App]:
    app = app_pkg.App.create_with_services(
        settings=app_pkg.Settings(
            config_path=config_path,
        ),
        machineio=machineio,
        cameraio=CameraIOShell(simulator_=simulator),
        pnp=pnp,
    )

    with lifespan(app):
        yield app


@pytest.fixture
def client(app: app_pkg.App) -> Generator[rpc.LiveTestClient]:
    rpc_service = rpc.Service()

    with lifespan(rpc_service):
        app_pkg.rpc.setup(app, rpc_service)
        yield rpc.LiveTestClient(rpc_service)
