# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Any

import pytest

from glimmer.common import resources
from glimmer.common.geometry import Vec2
from glimmer.common.itertools_ext import first
from glimmer.common.testing import OnFailFixture
from glimmer.machineio import LumenMotionController, MarlinI2CIO
from glimmer.pnp.job_simulation import JobSimulation
from glimmer.simulator import CameraIOShell, LumenModel, Simulator

from .job import Job, run_job
from .pnp import PickAndPlace
from .types import PickAndPlaceSettings


@pytest.fixture
def simulator(virtual_serial_simulator) -> Simulator:
    return virtual_serial_simulator


@pytest.fixture
def lumen(simulator: Simulator) -> LumenModel:
    return simulator.lumen


@pytest.fixture
def pnp(simulator: Simulator, virtual_serial_simulator_gcodeio) -> PickAndPlace:
    # TODO: Move all this somewhere else so it can be shared with pnp_simulation_test.py
    lumen = simulator.lumen
    gcodeio = virtual_serial_simulator_gcodeio

    simulator.reset()

    motion = LumenMotionController(
        gcodeio=gcodeio,
        i2cio=MarlinI2CIO(gcodeio),
    )
    cameraio = CameraIOShell(simulator_=simulator)

    settings = PickAndPlaceSettings()
    settings.homing_fiducial_position = lumen.datum_xy()
    settings.pick_dwell_time = 0
    settings.place_dwell_time = 0

    settings.bottom_camera.settle_time = 0
    settings.bottom_camera.position = lumen.bottom_camera.xy()
    settings.bottom_camera.pixels_per_mm = lumen.bottom_camera.pixels_per_mm
    settings.bottom_camera.flip_y = lumen.bottom_camera.flip_y
    settings.bottom_camera.image_size = lumen.bottom_camera.image_size

    settings.top_camera.settle_time = 0
    settings.top_camera.pixels_per_mm = lumen.top_camera.pixels_per_mm
    settings.top_camera.flip_y = lumen.top_camera.flip_y
    settings.top_camera.image_size = lumen.top_camera.image_size

    settings.nozzles["left"].offset = Vec2(lumen.left_nozzle.offset)
    settings.nozzles["right"].offset = Vec2(lumen.right_nozzle.offset)

    pnp = PickAndPlace(
        motion=motion,
        cameraio=cameraio,
        settings=settings,
    )

    pnp.set_homed()
    pnp.set_xy_calibrated()
    return pnp


@pytest.mark.slow
@pytest.mark.parametrize(
    "job_name",
    [
        "ftp",
        # "hydrogen",
    ],
)
def test_simulated_job(
    job_name: str, pnp: PickAndPlace, lumen: LumenModel, simulator: Simulator, onfail: OnFailFixture
):
    # Load job
    job_data: dict[str, Any] = resources.read_toml(f"{job_name}.job.toml")
    job = Job.create_from_tomldata(job_data)

    # Load test config
    config_data: dict[str, Any] = resources.read_toml(f"{job_name}.job.test.toml")
    job_sim = JobSimulation.create_from_tomldata(simulator=simulator, tomldata=config_data)

    # Setup simulator
    assert len(job.boards) == 1, "only one board at a time right now"
    job_sim.setup_simulator()

    # Get the board we're testing.
    board = first(job.boards.values())

    # Run job
    _ = run_job(job, pnp, job_sim.feeders)

    # Check result
    parts_and_placements = [
        (p.part, p.info)
        for p in board.placeable_placements().values()
        if p.part
        is not None  # NOTE: This part isn't strictly required, but the type checker doesn't know part can't be None.
    ]

    result = job_sim.check_board_placements(
        board=board.name,
        parts_and_placements=parts_and_placements,
    )

    onfail(result.save_images)

    result.assert_self()
