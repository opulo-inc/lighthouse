# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# Note: These tests use the Simulator to test the whole communication stack
# from Controller -> GCodeIO -> SerialIO.


import pytest

import glimmer.simulator as sim
from glimmer.common.geometry import TupleXYZ, Vec2
from glimmer.common.itertools_ext import first

from .pnp import PickAndPlace
from .pnp_simulation import create_pnp_with_simulator
from .vision.part_detection import PartDetector


@pytest.fixture
def lumen(virtual_serial_simulator: sim.Simulator) -> sim.Lumen:
    return virtual_serial_simulator.lumen


@pytest.fixture
def pnp(virtual_serial_simulator: sim.Simulator, virtual_serial_simulator_gcodeio) -> PickAndPlace:
    return create_pnp_with_simulator(simulator=virtual_serial_simulator, gcodeio=virtual_serial_simulator_gcodeio)


@pytest.fixture
def homed_pnp(pnp: PickAndPlace) -> PickAndPlace:
    pnp.set_homed()
    pnp.set_xy_calibrated()
    return pnp


def test_startup_and_visual_home(lumen: sim.Lumen, pnp: PickAndPlace):
    pnp.settings.homing_fiducial_position = Vec2(199, 201)

    assert not pnp.is_homed()
    assert not pnp.is_xy_calibrated()

    pnp.home()
    assert pnp.is_homed()

    pnp.calibrate_xy()
    assert pnp.is_xy_calibrated()

    # Should have homed close to the real fiducial position.
    assert lumen.xy().is_close(lumen.datum_xy(), rel=1e-3)


def test_calibrate_nozzle_offset(lumen: sim.Lumen, homed_pnp: PickAndPlace, save_debug_image_name):
    pnp = homed_pnp
    # pnp's default settings have the nozzle offset set to match the simulator, so this adds a small amount of error
    # to simulate real conditions.
    pnp.settings.nozzles["left"].offset += Vec2(4, 4)

    result = pnp.calibrate_nozzle_offset("left")

    if save_debug_image_name:
        result.save_chart(save_debug_image_name)

    assert pnp.settings.nozzles["left"].offset.is_close(lumen.left_nozzle.offset, rel=1e-3)


def test_pick_part(lumen: sim.Lumen, homed_pnp: PickAndPlace):
    pnp = homed_pnp

    lumen.add_part(definition="SOT-223", position=lumen.datum_xy())

    (x, y), z = lumen.datum_xy(), pnp.settings.workplane_z + 1
    pnp.pick_part("left", x, y, z)

    assert pnp.has_part("left")
    assert lumen.left_nozzle.part() is not None


def test_place_part(lumen: sim.Lumen, homed_pnp: PickAndPlace):
    pnp = homed_pnp

    lumen.left_nozzle.attach_part(definition="SOT-223")

    pnp.set_has_part("left")

    (x, y), z = lumen.datum_xy(), pnp.settings.workplane_z + 1
    pnp.place_part("left", x, y, z)

    assert not pnp.has_part("left")

    assert lumen.left_nozzle.part() is None
    assert len(lumen.parts) == 1
    part = first(lumen.parts.values())
    assert part.xy() == lumen.datum_xy()


def test_align_part_simple(lumen: sim.Lumen, homed_pnp: PickAndPlace, save_debug_image_name):
    pnp = homed_pnp

    lumen.left_nozzle.attach_part(definition="SOT-223")
    pnp.set_has_part("left")

    detector = PartDetector(part_diameter_mm=200, light_sensitivity=0.01)
    result = pnp.align_part(nozzle="left", detector=detector, target_rotation=45)

    if save_debug_image_name:
        result.save_chart(save_debug_image_name)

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


def test_align_part_with_offsets(lumen: sim.Lumen, homed_pnp: PickAndPlace, save_debug_image_name):
    pnp = homed_pnp

    lumen.left_nozzle.attach_part(definition="SOT-223", offset=(1, -1), rotation=-15)
    pnp.set_has_part("left")

    detector = PartDetector(part_diameter_mm=200, light_sensitivity=0.01)
    result = pnp.align_part(nozzle="left", detector=detector, target_rotation=45)

    if save_debug_image_name:
        result.save_chart(save_debug_image_name)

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


def test_pick_align_place_simple(lumen: sim.Lumen, homed_pnp: PickAndPlace, save_debug_image_name):
    pnp = homed_pnp
    pick_xyz: TupleXYZ = (lumen.datum_xy().x, lumen.datum_xy().y, pnp.settings.workplane_z + 1)
    place_xyz = pick_xyz

    # Pick
    lumen.add_part(definition="SOT-223", position=lumen.datum_xy())

    pnp.pick_part("left", *pick_xyz)

    assert pnp.has_part("left")
    assert lumen.left_nozzle.part() is not None

    # Align
    detector = PartDetector(part_diameter_mm=200, light_sensitivity=0.01)
    result = pnp.align_part(nozzle="left", detector=detector, target_rotation=45)

    if save_debug_image_name:
        result.save_chart(save_debug_image_name)

    # Place
    pnp.place_posed_part("left", *place_xyz)

    # Check
    assert not pnp.has_part("left"), "should not indicate a part is on the nozzle"
    assert lumen.left_nozzle.part() is None, "simulator should indicate no part on nozzle"
    assert len(lumen.parts) == 1, "simulator should show one part in workspace"

    part = first(lumen.parts.values())
    assert part.xy() == pytest.approx(lumen.datum_xy(), 1e-1), "part should be placed on the datum board"
    assert part.r().degrees == pytest.approx(45, 1e-1), "part should be rotated 45 degrees"


def test_pick_align_place_with_offsets(lumen: sim.Lumen, homed_pnp: PickAndPlace, save_debug_image_name):
    # Same as "test_pick_align_place_simple" but with offsets added to the part.
    pnp = homed_pnp
    pick_xyz: TupleXYZ = (lumen.datum_xy().x, lumen.datum_xy().y, pnp.settings.workplane_z + 1)
    place_xyz = pick_xyz

    # Pick
    lumen.add_part(
        definition="SOT-223",
        position=lumen.datum_xy() + Vec2(-1, 1),
        # 90 degrees for rotation in tape, 10 degrees for wiggle in tape.
        rotation=90 - 10,
    )
    pnp.pick_part("left", *pick_xyz)

    # Align
    detector = PartDetector(part_diameter_mm=200, light_sensitivity=0.01)
    result = pnp.align_part(
        nozzle="left",
        detector=detector,
        target_rotation=45,
        initial_rotation=90,
    )

    if save_debug_image_name:
        result.save_chart(save_debug_image_name)

    # Place
    pnp.place_posed_part("left", *place_xyz)

    # Check
    part = first(lumen.parts.values())
    assert part.xy() == pytest.approx(lumen.datum_xy(), 1e-1), "part should be placed on the datum board"
    assert part.r().degrees == pytest.approx(45, 1e-1), "part should be rotated 45 degrees"
