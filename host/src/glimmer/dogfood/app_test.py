# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/
from __future__ import annotations

from dataclasses import dataclass
from typing import override

import pytest

from glimmer.cameraio.cameraio import ICameraIO
from glimmer.common import resources
from glimmer.machineio import (
    IMachineIO,
    LumenMotionController,
    MarlinI2CIO,
    MarlinRS485IO,
)
from glimmer.machineio.machineio import MachineIOStub
from glimmer.photonio.photonio import PhotonIO
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.pnp_simulation import create_settings_from_simulator
from glimmer.simulator import Simulator
from glimmer.simulator.shells.cameraio_shell import CameraIOShell

from .app import DogfoodApp, ILumen, ILumenFactory


@pytest.fixture
def simulator(virtual_serial_simulator) -> Simulator:
    return virtual_serial_simulator


# TODO: Move this into machineio/simulator and/or machine LumenMachineIO work with this.
@pytest.fixture
def simulator_machineio(virtual_serial_simulator_gcodeio) -> MachineIOStub:
    gcodeio = virtual_serial_simulator_gcodeio
    i2cio = MarlinI2CIO(gcodeio)
    rs485io = MarlinRS485IO(gcodeio)
    return MachineIOStub(
        gcodeio=gcodeio,
        i2cio=i2cio,
        rs485io=rs485io,
        photonio=PhotonIO(rs485io),
        motion=LumenMotionController(gcodeio=gcodeio, i2cio=i2cio),
    )


@pytest.fixture
def lumen_factory(simulator: Simulator, simulator_machineio: MachineIOStub) -> ILumenFactory:
    simulator.reset()

    cameraio = CameraIOShell(simulator_=simulator)

    settings = create_settings_from_simulator(simulator)

    pnp = PickAndPlace(
        motion=simulator_machineio.motion(),
        cameraio=cameraio,
        settings=settings,
    )

    lumen = SimulatedLumen(
        simulator=simulator,
        machineio=simulator_machineio,
        cameraio=pnp.cameraio,
        pnp=pnp,
    )

    def _factory(settings):
        # TODO: Do something with settings
        return lumen

    return _factory


@dataclass
class SimulatedLumen(ILumen):
    simulator: Simulator
    machineio: IMachineIO
    cameraio: ICameraIO
    pnp: PickAndPlace

    @override
    def connect(self):
        pass

    @override
    def disconnect(self):
        pass


def test_basic(lumen_factory: ILumenFactory):
    app = DogfoodApp(
        lumen_factory=lumen_factory,
        settings_path=resources.path("dogfood-settings.toml"),
        job_config_path=resources.path("dogfood-job.toml"),
        feeders_config_path=resources.path("dogfood-feeders.toml"),
    )

    app.run_once()

    assert app.get_job_config() is not None
    assert app.get_feeders_config() is not None
