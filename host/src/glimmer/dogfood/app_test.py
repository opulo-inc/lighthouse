# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/
from __future__ import annotations

from dataclasses import dataclass
from typing import override

import pytest

from glimmer.cameraio.cameraio import ICameraIO
from glimmer.common import resources
from glimmer.common.itertools_ext import first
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


def test_startup_with_empty_configs(lumen_factory: ILumenFactory):
    app = DogfoodApp(
        lumen_factory=lumen_factory,
        settings_path=resources.path("dogfood-settings-empty.toml"),
        job_config_path=resources.path("dogfood-job-empty.toml"),
        feeders_config_path=resources.path("dogfood-feeders-empty.toml"),
    )

    app.startup()

    assert app.get_job_config() is not None
    assert app.get_feeders_config() is not None


def test_startup_with_basic_configs(lumen_factory: ILumenFactory):
    app = DogfoodApp(
        lumen_factory=lumen_factory,
        settings_path=resources.path("dogfood-settings.toml"),
        job_config_path=resources.path("dogfood-job.toml"),
        feeders_config_path=resources.path("dogfood-feeders.toml"),
    )

    app.startup()

    jobcfg = app.get_job_config()
    assert len(jobcfg.boards) == 1
    assert len(first(jobcfg.boards.values()).placements) > 1

    feederscfg = app.get_feeders_config()
    assert len(feederscfg.feeders) == 2


def test_preflight_setup(lumen_factory: ILumenFactory):
    app = DogfoodApp(
        lumen_factory=lumen_factory,
        settings_path=resources.path("dogfood-settings.toml"),
        job_config_path=resources.path("dogfood-job.toml"),
        feeders_config_path=resources.path("dogfood-feeders.toml"),
    )

    app.startup()

    app.set_job_board_enabled(board_name="ftp", enabled=False)
    assert app.get_job_config().boards["ftp"].is_enabled is False
    app.set_job_board_enabled(board_name="ftp", enabled=True)
    assert app.get_job_config().boards["ftp"].is_enabled is True

    app.set_job_board_placement_enabled(board_name="ftp", placement_reference="D2", enabled=False)
    assert app.get_job_config().boards["ftp"].placements["D2"].is_enabled is False
    app.set_job_board_placement_enabled(board_name="ftp", placement_reference="D2", enabled=True)
    assert app.get_job_config().boards["ftp"].placements["D2"].is_enabled is True

    app.set_feeders_config_feeder_enabled(feeder_name="photon:1", enabled=False)
    assert app.get_feeders_config().feeders["photon:1"].is_enabled is False
    app.set_feeders_config_feeder_enabled(feeder_name="photon:1", enabled=True)
    assert app.get_feeders_config().feeders["photon:1"].is_enabled is True

    app.set_feeders_config_feeder_part(feeder_name="photon:1", part_name="part1")
    assert app.get_feeders_config().feeders["photon:1"].part_name == "part1"
    app.set_feeders_config_feeder_pick_xyz(feeder_name="photon:1", pick_xyz=(42, 43, 44))
    assert app.get_feeders_config().feeders["photon:1"].pick_xyz == (42, 43, 44)
