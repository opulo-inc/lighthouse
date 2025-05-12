# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Any

import pytest

from glimmer.common import resources
from glimmer.common.itertools_ext import first
from glimmer.common.testing import OnFailFixture
from glimmer.simulator import Simulator

from .job import BoardConfig, Job, JobConfig
from .job_simulation import JobSimulation
from .placement_info import PlacementInfo
from .pnp import PickAndPlace
from .pnp_simulation import create_pnp_with_simulator


@pytest.fixture
def simulator(virtual_serial_simulator) -> Simulator:
    return virtual_serial_simulator


@pytest.fixture
def pnp(simulator: Simulator, virtual_serial_simulator_gcodeio) -> PickAndPlace:
    pnp = create_pnp_with_simulator(simulator=simulator, gcodeio=virtual_serial_simulator_gcodeio)
    pnp.set_homed()
    pnp.set_xy_calibrated()
    return pnp


def get_parts_and_placements(board: BoardConfig) -> list[tuple[str, PlacementInfo]]:
    return [
        (p.part, p.info)
        for p in board.placeable_placements().values()
        if p.part
        is not None  # NOTE: This part isn't strictly required, but the type checker doesn't know part can't be None.
    ]


@pytest.mark.slow
def test_simulated_job_with_no_visuals(pnp: PickAndPlace, simulator: Simulator, save_debug_images):
    job_name = "ftp"

    # Load job config
    job_data: dict[str, Any] = resources.read_toml(f"{job_name}.job.toml")
    job_config = JobConfig.create_from_tomldata(job_data)

    # Load test config
    config_data: dict[str, Any] = resources.read_toml(f"{job_name}.job.test.toml")
    job_sim = JobSimulation.create_from_tomldata(simulator=simulator, tomldata=config_data)

    # Setup simulator
    job_sim.setup_simulator()

    # Get the board we're testing.
    board = first(job_config.boards.values())

    # Disable all visual features
    job_config.use_visual_home = False
    job_config.use_visual_nozzle_calibration = False
    for board in job_config.boards.values():
        board.use_visual_positioning = False

    for part in job_config.parts.values():
        part.use_visual_align = False

    # Create job
    job = Job(config=job_config, pnp=pnp, feeders=job_sim.feeders, save_timelines=save_debug_images)

    # Preflight & run
    job.preflight()
    job.run()

    # Check result
    parts_and_placements = get_parts_and_placements(board)
    result = job_sim.check_board_placements(
        board=board.name,
        parts_and_placements=parts_and_placements,
    )

    # onfail(result.save_images)
    result.save_images()

    result.assert_self()


@pytest.mark.slow
@pytest.mark.parametrize(
    "job_name",
    [
        "ftp",
        pytest.param("hydrogen", marks=pytest.mark.xfail(reason="diodes are all goofed up")),
    ],
)
def test_simulated_job(
    job_name: str, pnp: PickAndPlace, simulator: Simulator, onfail: OnFailFixture, *, save_debug_images: bool
):
    # Load job
    job_data: dict[str, Any] = resources.read_toml(f"{job_name}.job.toml")
    job_config = JobConfig.create_from_tomldata(job_data)

    # Load test config
    config_data: dict[str, Any] = resources.read_toml(f"{job_name}.job.test.toml")
    job_sim = JobSimulation.create_from_tomldata(simulator=simulator, tomldata=config_data)

    # Setup simulator
    assert len(job_config.boards) == 1, "only one board at a time right now"
    job_sim.setup_simulator()

    # Get the board we're testing.
    board = first(job_config.boards.values())

    # Create job
    job = Job(config=job_config, pnp=pnp, feeders=job_sim.feeders, save_timelines=save_debug_images)

    # Preflight & run
    job.preflight()
    job.run()

    # Check result
    parts_and_placements = get_parts_and_placements(board)
    result = job_sim.check_board_placements(
        board=board.name,
        parts_and_placements=parts_and_placements,
    )

    # onfail(result.save_images)
    result.save_images()

    result.assert_self()
