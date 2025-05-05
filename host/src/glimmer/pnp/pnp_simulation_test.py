# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# Note: These tests use the Simulator to test the whole communication stack
# from Controller -> GCodeIO -> SerialIO.


import pytest

from glimmer.common.geometry import Vec2
from glimmer.machineio import LumenMotionController, MarlinI2CIO
from glimmer.simulator import CameraIOShell, Simulator

from .pnp import PickAndPlace
from .types import PickAndPlaceSettings


@pytest.fixture
def simulator(virtual_serial_simulator) -> Simulator:
    return virtual_serial_simulator


@pytest.fixture
def pnp(simulator, virtual_serial_simulator_gcodeio) -> PickAndPlace:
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


def test_startup_and_visual_home(simulator, pnp):
    pnp.settings.homing_fiducial_position = Vec2(199, 201)

    assert not pnp.is_homed()
    assert not pnp.is_xy_calibrated()

    pnp.home()
    assert pnp.is_homed()

    pnp.calibrate_xy()
    assert pnp.is_xy_calibrated()

    # Should have homed close to the real fiducial position.
    assert simulator.lumen.xy().is_close(simulator.lumen.datum_xy(), rel=1e-3)


def test_calibrate_nozzle_offset(simulator, homed_pnp: PickAndPlace, save_debug_images):
    pnp = homed_pnp
    # pnp's default settings have the nozzle offset set to match the simulator, so this adds a small amount of error
    # to simulate real conditions.
    pnp.settings.nozzles["left"].offset += Vec2(4, 4)

    pnp.calibrate_nozzle_offset("left", save_timelines=save_debug_images)

    assert pnp.settings.nozzles["left"].offset.is_close(simulator.lumen.left_nozzle.offset, rel=1e-3)


# TODO: Test pick and place part?
