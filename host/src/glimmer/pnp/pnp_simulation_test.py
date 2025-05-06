# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# Note: These tests use the Simulator to test the whole communication stack
# from Controller -> GCodeIO -> SerialIO.


import pytest

from glimmer.common.geometry import Vec2
from glimmer.common.geometry.vec3 import TupleXYZ
from glimmer.machineio import LumenMotionController, MarlinI2CIO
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
    return pnp


@pytest.fixture
def homed_pnp(pnp: PickAndPlace) -> PickAndPlace:
    pnp.set_homed()
    pnp.set_xy_calibrated()
    return pnp


def test_startup_and_visual_home(lumen: LumenModel, pnp: PickAndPlace):
    pnp.settings.homing_fiducial_position = Vec2(199, 201)

    assert not pnp.is_homed()
    assert not pnp.is_xy_calibrated()

    pnp.home()
    assert pnp.is_homed()

    pnp.calibrate_xy()
    assert pnp.is_xy_calibrated()

    # Should have homed close to the real fiducial position.
    assert lumen.xy().is_close(lumen.datum_xy(), rel=1e-3)


def test_calibrate_nozzle_offset(lumen: LumenModel, homed_pnp: PickAndPlace, save_debug_images):
    pnp = homed_pnp
    # pnp's default settings have the nozzle offset set to match the simulator, so this adds a small amount of error
    # to simulate real conditions.
    pnp.settings.nozzles["left"].offset += Vec2(4, 4)

    pnp.calibrate_nozzle_offset("left", save_timelines=save_debug_images)

    assert pnp.settings.nozzles["left"].offset.is_close(lumen.left_nozzle.offset, rel=1e-3)


def test_pick_part(lumen: LumenModel, homed_pnp: PickAndPlace):
    pnp = homed_pnp

    lumen.add_part("SOT-223", position=lumen.datum_xy())

    (x, y), z = lumen.datum_xy(), pnp.settings.workplane_z + 1
    pnp.pick_part("left", x, y, z)

    assert pnp.has_part("left")
    assert lumen.left_nozzle.part() is not None


def test_place_part(lumen: LumenModel, homed_pnp: PickAndPlace):
    pnp = homed_pnp

    lumen.left_nozzle.attach_part("SOT-223")

    pnp.set_has_part("left")

    (x, y), z = lumen.datum_xy(), pnp.settings.workplane_z + 1
    pnp.place_part("left", x, y, z)

    assert not pnp.has_part("left")

    assert lumen.left_nozzle.part() is None
    assert len(lumen.parts) == 1
    part = lumen.parts[0]
    assert part.xy() == lumen.datum_xy()


def test_align_part_simple(lumen: LumenModel, homed_pnp: PickAndPlace, save_debug_image_name):
    pnp = homed_pnp

    lumen.left_nozzle.attach_part("SOT-223")
    pnp.set_has_part("left")

    detector = PartDetector(part_diameter_mm=200, light_sensitivity=0.01)
    result = pnp.align_part(nozzle="left", detector=detector, target_rotation=45)

    if save_debug_image_name:
        result.create_timeline_chart().save(save_debug_image_name)

    # Check the resulting saved pose
    nozzle_state = pnp.state().nozzles["left"]
    assert nozzle_state.has_part_pose
    # the part offset is from the head position, not the nozzle position like it is in the simulator.
    assert nozzle_state.part_offset == pytest.approx(pnp.settings.nozzles["left"].offset, 1e-1, 1e-1)
    assert nozzle_state.part_rotation.degrees == pytest.approx(45, 1e-1)

    # Check the simulator to ensure the part was aligned correctly.
    sim_part = lumen.left_nozzle.part()
    assert sim_part is not None
    assert sim_part.xy() == pytest.approx(lumen.bottom_camera_xyz().xy, 1e-1)
    assert sim_part.r().degrees == pytest.approx(45, 1e-1)


def test_align_part_with_offsets(lumen: LumenModel, homed_pnp: PickAndPlace, save_debug_image_name):
    pnp = homed_pnp

    lumen.left_nozzle.attach_part("SOT-223", offset=(1, -1), rotation=-15)
    pnp.set_has_part("left")

    detector = PartDetector(part_diameter_mm=200, light_sensitivity=0.01)
    result = pnp.align_part(nozzle="left", detector=detector, target_rotation=45)

    if save_debug_image_name:
        result.create_timeline_chart().save(save_debug_image_name)

    # Check the resulting saved pose - it should reflect the offsets we introduced when attaching the part.
    nozzle_state = pnp.state().nozzles["left"]
    assert nozzle_state.has_part_pose
    # the part offset is from the head position, not the nozzle position like it is in the simulator.
    nozzle_offset = pnp.settings.nozzles["left"].offset
    assert nozzle_state.part_offset == pytest.approx(nozzle_offset + Vec2(1, -1), 1e-1, 1e-1)
    assert nozzle_state.part_rotation.degrees == pytest.approx(45 + 15, 1e-1)

    # Check the simulator to ensure the part was aligned correctly.
    sim_part = lumen.left_nozzle.part()
    assert sim_part is not None
    assert sim_part.xy() == pytest.approx(lumen.bottom_camera_xyz().xy, 1e-1)
    assert sim_part.r().degrees == pytest.approx(45, 1e-1)


def test_pick_align_place_simple(lumen: LumenModel, homed_pnp: PickAndPlace, save_debug_image_name):
    pnp = homed_pnp
    pick_xyz: TupleXYZ = (lumen.datum_xy().x, lumen.datum_xy().y, pnp.settings.workplane_z + 1)
    place_xyz = pick_xyz

    # Pick
    lumen.add_part("SOT-223", position=lumen.datum_xy())

    pnp.pick_part("left", *pick_xyz)

    assert pnp.has_part("left")
    assert lumen.left_nozzle.part() is not None

    # Align
    detector = PartDetector(part_diameter_mm=200, light_sensitivity=0.01)
    result = pnp.align_part(nozzle="left", detector=detector, target_rotation=45)

    if save_debug_image_name:
        result.create_timeline_chart().save(save_debug_image_name)

    # Place
    pnp.place_posed_part("left", *place_xyz)

    # Check
    assert not pnp.has_part("left"), "should not indicate a part is on the nozzle"
    assert lumen.left_nozzle.part() is None, "simulator should indicate no part on nozzle"
    assert len(lumen.parts) == 1, "simulator should show one part in workspace"

    part = lumen.parts[0]
    assert part.xy() == pytest.approx(lumen.datum_xy(), 1e-1), "part should be placed on the datum board"
    assert part.r().degrees == pytest.approx(45, 1e-1), "part should be rotated 45 degrees"


def test_pick_align_place_with_offsets(lumen: LumenModel, homed_pnp: PickAndPlace, save_debug_image_name):
    # Same as "test_pick_align_place_simple" but with offsets added to the part.
    pnp = homed_pnp
    pick_xyz: TupleXYZ = (lumen.datum_xy().x, lumen.datum_xy().y, pnp.settings.workplane_z + 1)
    place_xyz = pick_xyz

    # Pick
    lumen.add_part("SOT-223", position=lumen.datum_xy() + Vec2(-1, 1), rotation=-10)
    pnp.pick_part("left", *pick_xyz)

    # Align
    detector = PartDetector(part_diameter_mm=200, light_sensitivity=0.01)
    result = pnp.align_part(nozzle="left", detector=detector, target_rotation=45)

    if save_debug_image_name:
        result.create_timeline_chart().save(save_debug_image_name)

    # Place
    pnp.place_posed_part("left", *place_xyz)

    # Check
    part = lumen.parts[0]
    assert part.xy() == pytest.approx(lumen.datum_xy(), 1e-1), "part should be placed on the datum board"
    assert part.r().degrees == pytest.approx(45, 1e-1), "part should be rotated 45 degrees"
