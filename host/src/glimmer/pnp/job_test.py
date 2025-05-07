# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Protocol, override

import numpy as np
import pytest

from glimmer.common import colormaps, resources
from glimmer.common.geometry import Angle, Vec2, Vec2Like, Vec3
from glimmer.common.itertools_ext import first
from glimmer.machineio import LumenMotionController, MarlinI2CIO
from glimmer.simulator import CameraIOShell, LumenModel, Simulator
from glimmer.vision.annotation import Annotator

from .board_posed_placements import BoardPosedPlacements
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
    check_placements(simulator=simulator, job=job)


def check_placements(
    *,
    simulator: Simulator,
    job: Job,
    # TODO: Figure out better values for these.
    max_positional_error=0.5,
    max_rotational_error=5,
):
    lumen = simulator.lumen
    lumen.move_to_datum()

    simulated_board = first(lumen.boards)

    board_view = simulator.visualizer.render_board(board=simulated_board, render_size=(2000, 2000))
    board_view.save("result.png")

    true_posed_placements = BoardPosedPlacements(
        board_pose=simulated_board.pose(),
        placements=[
            # TODO: Move this into Job/Board
            p.info
            for p in first(job.boards.values()).placements.values()
            if p.is_enabled and not p.is_fiducial
        ],
    )

    ann = Annotator(board_view)

    placement_errors: dict[str, float] = {}

    for true_placement in true_posed_placements:
        # lumen.add_part(
        #     true_placement.info.package,
        #     position=true_placement.world_position(),
        #     rotation=true_placement.world_rotation(),
        # )

        found_part = lumen.find_part_by_xy(true_placement.world_position(), tolerance=1e-1)

        if found_part is not None:
            delta_p = (true_placement.world_position() - found_part.xy()).magnitude()
            delta_r = (true_placement.world_rotation() - found_part.r()).degrees
            positional_error = delta_p / max_positional_error
            rotational_error = abs(delta_r) / max_rotational_error
            # NOTE: total error is squared, making observations further from ideal have higher weight.
            total_error: float = np.mean([positional_error, rotational_error], dtype=float) ** 2
            found_xy = found_part.xy()
            found_r = found_part.r()
        else:
            total_error = 1.0
            found_xy = true_placement.world_position()
            found_r = Angle(degrees=0)
            delta_r = 0

        color = colormaps.normalized(
            colormaps.isoluminant_blue_pink(),
            total_error,
            clip=True,
        )

        placement_errors[true_placement.info.reference] = total_error

        true_placement.draw(
            annotator=ann, radius=1, color=color, label=f"{true_placement.info.reference}\n{total_error * 100:0.0f}%"
        )
        ann.draw_crosshairs(
            *found_xy,
            radius=0.3,
            space="world",
            color=color,
            outline_thickness=ann.styles.reticle_outline_thickness,
            outline_color=ann.styles.reticle_outline_color,
            direction=45,
        )
        if delta_r > max_rotational_error:
            ann.draw_rotation_marker(
                position=found_xy,
                start=found_r,
                delta=Angle(degrees=delta_r),
                space="world",
                radius=2,
                color=color,
                draw_extension_lines=False,
            )

    ann.save("annotated.png")

    for reference, error in placement_errors.items():
        assert error < 1.0, f"{reference} total error {error:0.2f} should be less than 1.0"
