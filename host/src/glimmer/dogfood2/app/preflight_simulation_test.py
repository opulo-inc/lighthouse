# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from types import NoneType

import pytest

from glimmer.common import resources
from glimmer.dogfood2.app.preflight import mechanical_home, visual_home
from glimmer.dogfood2.common.lifespan import lifespan
from glimmer.dogfood2.common.rpc import RPCServerService
from glimmer.dogfood2.common.rpc.service import RPCTestClient
from glimmer.pnp import PickAndPlace
from glimmer.pnp.pnp_simulation import create_settings_from_simulator
from glimmer.simulator import CameraIOShell, Simulator
from glimmer.simulator.shells.background_shell import BackgroundShell
from glimmer.simulator.shells.machineio_shell import MachineIOShell

from . import preflight
from .app import App
from .rpc import setup_rpc
from .settings import Settings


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
def app(simulator: Simulator, machineio: MachineIOShell, pnp: PickAndPlace) -> Generator[App]:
    config_path = resources.path("configs/ring-light-two")

    app = App.create_with_services(
        settings=Settings(
            config_path=config_path,
        ),
        machineio=machineio,
        cameraio=CameraIOShell(simulator_=simulator),
        pnp=pnp,
    )

    with lifespan(app):
        yield app


@pytest.fixture
def rpc(app: App) -> Generator[RPCTestClient]:
    rpc = RPCServerService()

    with lifespan(rpc):
        setup_rpc(app, rpc)
        yield RPCTestClient(rpc)


def test_preflight_workflow(app: App, rpc: RPCTestClient):
    rpc.call("app.start_preflight")

    result = rpc.call(preflight.rpc.Preflight, "preflight.get")

    #
    # MECHANICAL HOME
    #
    assert result.current_step == "mechanical_home", "should have immediately started mechanical home step"

    result = rpc.call(mechanical_home.rpc.Check, "preflight.mechanical_home.get")
    assert result.is_optional is False, "mechanical home should not be optional"
    assert result.state == "prepared", "mechanical home step should have already disabled steppers"

    rpc.call(NoneType, "preflight.mechanical_home.home")

    result = rpc.call(mechanical_home.rpc.Check, "preflight.mechanical_home.get")
    assert result.state == "homed", "should now be homed"

    rpc.call(NoneType, "preflight.mechanical_home.confirm")

    result = rpc.call(preflight.rpc.Preflight, "preflight.get")
    assert result.current_step != "mechanical_home", "mechanical home step should be complete"
    assert result.steps[0].state == "completed", "mechanical home step should be completed"

    #
    # VISUAL HOME
    #
    result = rpc.call(preflight.rpc.Preflight, "preflight.get")
    assert result.current_step == "visual_home", "should have moved on to visual home step"

    result = rpc.call(visual_home.rpc.Check, "preflight.visual_home.get")
    assert result.is_optional is False, "visual home should not be optional"
    assert result.state == "started", "should be at 'started', waiting for the operator to start the step"
