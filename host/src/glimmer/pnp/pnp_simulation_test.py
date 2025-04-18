# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# Note: These tests use the Simulator to test the whole communication stack
# from Controller -> GCodeIO -> SerialIO.

from collections.abc import Callable
from typing import override

import pytest

from glimmer.cameraio.cameraio import CameraIOState, CameraName, ICameraIO
from glimmer.cameraio.errors import SnapshotError
from glimmer.cameraio.types import CameraControls, CameraControlValues
from glimmer.common.canvas2d.types import IImageBitmap
from glimmer.common.geometry import Vec2D
from glimmer.machineio.lumen_motion_controller import LumenMotionController
from glimmer.machineio.marlin_i2cio import MarlinI2CIO
from glimmer.machineio.serial_gcodeio import SerialGCodeIO
from glimmer.pnp.pnp import PickAndPlace
from glimmer.pnp.types import PickAndPlaceSettings
from glimmer.simulator.lumen_simulator import LumenSimulator, LumenSimulatorState
from glimmer.simulator.visualizer import Visualizer


class CameraIOStub(ICameraIO):
    def __init__(self, simulator_state: Callable[..., LumenSimulatorState], visualizer: Visualizer):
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
    visualizer = Visualizer()
    motion = LumenMotionController(gcodeio=simulator_gcodeio, i2cio=simulator_i2cio)
    cameraio = CameraIOStub(lambda: simulator.state, visualizer=visualizer)
    settings = PickAndPlaceSettings(
        homing_fiducial_position=Vec2D(199, 201),
    )
    settings.bottom_camera.settle_time = 0
    settings.top_camera.settle_time = 0

    pnp = PickAndPlace(
        motion=motion,
        cameraio=cameraio,
        settings=settings,
    )
    return pnp


def test_startup_and_visual_home(pnp: PickAndPlace, simulator: LumenSimulator) -> None:
    assert not pnp.is_homed()
    assert not pnp.is_xy_calibrated()

    pnp.home()
    assert pnp.is_homed()

    pnp.calibrate_xy()
    assert pnp.is_xy_calibrated()

    # Should have homed close to the real fiducial position.
    assert simulator.state.xy().is_close(simulator.state.datum_board_position, rel=1e-3)
