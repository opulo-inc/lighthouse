# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# Note: These tests use the Simulator to test the whole communication stack
# from Controller -> GCodeIO -> SerialIO.


from dataclasses import dataclass
from typing import Protocol, override

import pytest

from glimmer.common import resources
from glimmer.common.geometry import Vec2, Vec2Like, Vec3
from glimmer.machineio import LumenMotionController, MarlinI2CIO
from glimmer.pnp.board_pose_measurement import BoardPoseMeasurer
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.pnp.placement_info import load_placement_file
from glimmer.pnp.vision.part_detection import PartDetector
from glimmer.simulator import CameraIOShell, LumenModel, Simulator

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


class Feeder(Protocol):
    def pick_xyz(self) -> Vec3: ...
    def feed(self) -> bool: ...


@dataclass(kw_only=True)
class SimpleSimulatedFeeder(Feeder):
    lumen: LumenModel
    part: str
    pick_xy: Vec2Like

    @override
    def pick_xyz(self) -> Vec3:
        return Vec3(self.pick_xy, self.lumen.workplane_z)

    @override
    def feed(self) -> bool:
        xyz = self.pick_xyz()
        self.lumen.add_part(self.part, position=xyz.xy, z_bottom=xyz.z)
        return True


def test_rough_impl_sketch(pnp: PickAndPlace, lumen: LumenModel, simulator: Simulator):
    # Setup simulator
    lumen.add_board("ftp", position=(250, 200))

    # Load placements
    placements = load_placement_file(resources.datasets_path("placement-data/ftp-top.pos"))
    workplane_z = pnp.settings.workplane_z

    # Setup feeders
    led_feeder = SimpleSimulatedFeeder(lumen=lumen, part="LED_0603_1608Metric", pick_xy=(50, 50))
    res_feeder = SimpleSimulatedFeeder(lumen=lumen, part="R_0603_1608Metric", pick_xy=(60, 50))

    # Initialize motion
    pnp.home()
    pnp.calibrate_xy()
    pnp.calibrate_nozzle_offset(nozzle="left")

    # Triangulate board
    rough_fiducial_positions = {ref: Vec2(250, 200) + placements[ref].position for ref in ("FID1", "FID2", "FID3")}

    measurer = BoardPoseMeasurer()
    seeker = pnp.create_fiducial_seeker()

    for ref, approx_position in rough_fiducial_positions.items():
        placement = placements[ref]
        measurer.measure_fiducial(
            ref=ref,
            seeker=seeker,
            board_position=placement.position,
            approx_world_position=approx_position,
        )

    board_pose = measurer.estimate_board_pose()

    # Pose placements
    posed_placements = BoardPosedPlacements(board_pose=board_pose, placements=placements)

    # Feed, pick, align, and place items
    for placement in posed_placements:
        placement_world_position = placement.world_position()

        match placement.info.package:
            case "LED_0603_1608Metric":
                feeder = led_feeder
            case "R_0603_1608Metric":
                feeder = res_feeder
            case _:
                continue

        feeder.feed()
        pick_xyz = feeder.pick_xyz()

        pnp.pick_part("left", pick_xyz.x, pick_xyz.y, pick_xyz.z)

        pnp.align_part(
            nozzle="left",
            detector=PartDetector(part_radius=200, light_sensitivity=0.01),
            target_rotation=placement.rotation.degrees,
        )

        pnp.place_posed_part(
            "left",
            placement_world_position.x,
            placement_world_position.y,
            workplane_z,
        )

    # Capture result
    lumen.move_to_datum()
    board_view = simulator.visualizer.render_board()
    board_view.save("board.png")
