# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, override

import pytest

from glimmer.common import resources
from glimmer.common.geometry import Vec2, Vec2Like, Vec3
from glimmer.common.itertools_ext import first
from glimmer.machineio import LumenMotionController, MarlinI2CIO
from glimmer.pnp.job_simulation import check_placements
from glimmer.simulator import CameraIOShell, LumenModel, Simulator
from glimmer.simulator.models.part import PartInfo

from .job import IFeederService, Job, run_job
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


class IFeeder(Protocol):
    def feed(self) -> Vec3: ...


@dataclass(kw_only=True)
class VirtualFeeder(IFeeder):
    lumen: LumenModel
    part: PartInfo
    pick_xy: Vec2Like

    @override
    def feed(self) -> Vec3:
        xyz = Vec3(self.pick_xy, self.lumen.workplane_z)
        self.lumen.add_part(self.part, position=xyz.xy, z_bottom=xyz.z)
        return xyz


@dataclass(kw_only=True)
class VirtualFeederService(IFeederService):
    job_parts_to_simulator_parts: dict[str, PartInfo] = field(default_factory=dict)
    feeders_by_job_part: dict[str, IFeeder] = field(default_factory=dict)
    pick_xy_start: Vec2Like = (50, 50)
    pick_xy_step: Vec2Like = (10, 0)

    def add_feeder(self, lumen: LumenModel, job_part: str) -> VirtualFeeder:
        pick_xy = Vec2(self.pick_xy_start) + Vec2(self.pick_xy_step).scale(len(self.feeders_by_job_part))
        feeder = VirtualFeeder(
            lumen=lumen,
            part=self.job_parts_to_simulator_parts[job_part],
            pick_xy=pick_xy,
        )
        self.feeders_by_job_part[job_part] = feeder
        return feeder

    @override
    def feed_part(self, part: str) -> Vec3:
        return self.feeders_by_job_part[part].feed()


@pytest.mark.slow
@pytest.mark.parametrize(
    "job_name",
    [
        # "ftp",
        "hydrogen",
    ],
)
def test_simulated_job(job_name: str, pnp: PickAndPlace, lumen: LumenModel, simulator: Simulator):
    # Load test configuration
    job_config: dict[str, Any] = resources.read_toml(f"{job_name}.job.toml")
    test_config: dict[str, Any] = resources.read_toml(f"{job_name}.job.test.toml")

    # Load job
    job = Job.create_from_tomldata(job_config)

    # Setup simulator
    assert len(job.boards) == 1, "only one board at a time right now"
    expected_board = first(job.boards.values())
    board_config = test_config["board"]
    actual_board = lumen.add_board(
        board_config["name"], position=board_config.get("position", (0, 0)), rotation=board_config.get("rotation", 0)
    )

    # Setup feeders
    job_parts_to_simulator_parts: dict[str, PartInfo] = {
        job_part: PartInfo.load(sim_part) for job_part, sim_part in test_config["part_map"].items()
    }
    feeder_service = VirtualFeederService(job_parts_to_simulator_parts=job_parts_to_simulator_parts)

    for feeder_config in test_config.get("feeders", []):
        feeder_service.add_feeder(lumen, feeder_config["job_part"])

    # Capture initial state
    simulator.visualizer.render_overview().save("start.png")

    # Run job
    _ = run_job(job, pnp, feeder_service)

    # TODO: Check result
    result = check_placements(
        simulator=simulator,
        job=job,
        job_parts_to_simulator_parts=job_parts_to_simulator_parts,
        expected_board=expected_board,
        actual_board=actual_board,
    )
    result.save_images()
    result.assert_self()
