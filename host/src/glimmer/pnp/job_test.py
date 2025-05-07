# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, override

import pytest

from glimmer.common import resources
from glimmer.common.geometry import Vec2, Vec2Like, Vec3
from glimmer.machineio import LumenMotionController, MarlinI2CIO
from glimmer.simulator import CameraIOShell, LumenModel, Simulator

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
    part: str
    pick_xy: Vec2Like

    @override
    def feed(self) -> Vec3:
        xyz = Vec3(self.pick_xy, self.lumen.workplane_z)
        self.lumen.add_part(self.part, position=xyz.xy, z_bottom=xyz.z)
        return xyz


@dataclass
class VirtualFeederService(IFeederService):
    feeders_by_part: dict[str, IFeeder] = field(default_factory=dict)

    @override
    def feed_part(self, part: str) -> Vec3:
        return self.feeders_by_part[part].feed()


@pytest.mark.slow
@pytest.mark.parametrize(
    "job_name",
    [
        "ftp",
        "hydrogen",
    ],
)
def test_simulated_job(job_name: str, pnp: PickAndPlace, lumen: LumenModel, simulator: Simulator):
    # Load test configuration
    job_config: dict[str, Any] = resources.read_toml(f"{job_name}.job.toml")
    test_config: dict[str, Any] = resources.read_toml(f"{job_name}.job.test.toml")

    # Load job
    job = Job.create_from_tomldata(job_config)

    # Setup feeders
    feeder_service = VirtualFeederService()
    for n, feeder_config in enumerate(test_config.get("feeders", [])):
        feeder_service.feeders_by_part[feeder_config["job_part"]] = VirtualFeeder(
            lumen=lumen,
            part=feeder_config["simulator_part"],
            pick_xy=(50 + 10 * n, 50),
        )

    # Setup simulator
    board_config = test_config["board"]
    lumen.add_board(
        board_config["name"], position=board_config.get("position", (0, 0)), rotation=board_config.get("rotation", 0)
    )

    # Capture initial state
    simulator.visualizer.render_overview().save("start.png")

    # Run job
    _ = run_job(job, pnp, feeder_service)

    # TODO: Check result

    # Capture result
    lumen.move_to_datum()
    board_view = simulator.visualizer.render_board()
    board_view.save("result.png")
