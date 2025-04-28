# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# Note: These tests use the Simulator to test the whole communication stack
# from Controller -> GCodeIO -> SerialIO.

from collections.abc import Callable
from typing import override

import pytest

from glimmer.cameraio import CameraControls, CameraControlValues, CameraIOState, CameraName, ICameraIO, SnapshotError
from glimmer.common.canvas2d import IImageBitmap
from glimmer.common.geometry import Vec2
from glimmer.machineio import LumenMotionController, MarlinI2CIO, SerialGCodeIO
from glimmer.simulator import LumenSimulator, SimulatorState, Visualizer

from .pnp import PickAndPlace
from .types import PickAndPlaceSettings


class CameraIOStub(ICameraIO):
    def __init__(self, simulator_state: Callable[..., SimulatorState], visualizer: Visualizer):
        super().__init__()
        self.simulator_state_ = simulator_state
        self.visualizer_ = visualizer
        self.state_ = CameraIOState()

    @override
    def state(self) -> CameraIOState:
        return self.state_

    @override
    def set_camera_controls(self, camera: CameraName, controls: CameraControlValues) -> CameraControls:
        raise NotImplementedError

    @override
    def take_snapshot(self, camera: CameraName) -> IImageBitmap:
        match camera:
            case "top":
                return self.visualizer_.capture_top_image(self.simulator_state_())
            case "bottom":
                return self.visualizer_.capture_bottom_image(self.simulator_state_())
            case _:
                raise SnapshotError()


@pytest.fixture
def pnp(simulator: LumenSimulator, simulator_gcodeio: SerialGCodeIO, simulator_i2cio: MarlinI2CIO) -> PickAndPlace:
    simulator.reset()
    state = simulator.state
    visualizer = Visualizer()
    motion = LumenMotionController(gcodeio=simulator_gcodeio, i2cio=simulator_i2cio)
    cameraio = CameraIOStub(lambda: simulator.state, visualizer=visualizer)
    settings = PickAndPlaceSettings(
        homing_fiducial_position=Vec2(simulator.state.datum_board_position),
    )

    settings.homing_fiducial_position = Vec2(state.datum_board_position)

    settings.bottom_camera.settle_time = 0
    settings.bottom_camera.position = state.bottom_camera.position()
    settings.bottom_camera.pixels_per_mm = state.bottom_camera.pixels_per_mm
    settings.bottom_camera.flip_y = state.bottom_camera.flip_y
    settings.bottom_camera.image_size = state.bottom_camera.image_size

    settings.top_camera.settle_time = 0
    settings.top_camera.pixels_per_mm = state.top_camera.pixels_per_mm
    settings.top_camera.flip_y = state.top_camera.flip_y
    settings.top_camera.image_size = state.top_camera.image_size

    settings.nozzles["left"].offset = Vec2(state.left_nozzle.offset)
    settings.nozzles["right"].offset = Vec2(state.right_nozzle.offset)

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


def test_startup_and_visual_home(pnp: PickAndPlace, simulator: LumenSimulator):
    pnp.settings.homing_fiducial_position = Vec2(199, 201)

    assert not pnp.is_homed()
    assert not pnp.is_xy_calibrated()

    pnp.home()
    assert pnp.is_homed()

    pnp.calibrate_xy()
    assert pnp.is_xy_calibrated()

    # Should have homed close to the real fiducial position.
    assert simulator.state.xy().is_close(simulator.state.datum_board_position, rel=1e-3)


def test_calibrate_nozzle_offset(homed_pnp: PickAndPlace, simulator: LumenSimulator):
    pnp = homed_pnp
    # pnp's default settings have the nozzle offset set to match the simulator, so this adds a small amount of error
    # to simulate real conditions.
    pnp.settings.nozzles["left"].offset += Vec2(4, 4)

    pnp.calibrate_nozzle_offset("left", save_timelines=True)

    assert pnp.settings.nozzles["left"].offset.is_close(simulator.state.left_nozzle.offset, rel=1e-3)


# TODO: Test pick and place part?
