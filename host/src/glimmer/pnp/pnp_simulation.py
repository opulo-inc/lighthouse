# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common.geometry import Vec2
from glimmer.machineio import LumenMotionController, MarlinI2CIO
from glimmer.machineio.gcodeio import IGCodeIO
from glimmer.simulator import CameraIOShell, Simulator

from .pnp import PickAndPlace
from .types import PickAndPlaceSettings


def create_pnp_with_simulator(simulator: Simulator, gcodeio: IGCodeIO) -> PickAndPlace:
    simulator.reset()
    motion = LumenMotionController(
        gcodeio=gcodeio,
        i2cio=MarlinI2CIO(gcodeio),
    )
    cameraio = CameraIOShell(simulator_=simulator)
    settings = create_settings_from_simulator(simulator)
    pnp = PickAndPlace(
        motion=motion,
        cameraio=cameraio,
        settings=settings,
    )
    return pnp


def create_settings_from_simulator(simulator: Simulator) -> PickAndPlaceSettings:
    lumen = simulator.lumen
    settings = PickAndPlaceSettings()
    settings.homing_fiducial_position = lumen.datum_xy()
    settings.bottom_camera.settle_time = 0
    settings.pick_dwell_time = 0
    settings.place_dwell_time = 0
    settings.workplane_z = lumen.workplane_z
    settings.bottom_camera.position = lumen.bottom_camera.xy()
    settings.bottom_camera.pixels_per_mm = lumen.bottom_camera.pixels_per_mm
    settings.bottom_camera.flip_y = lumen.bottom_camera.flip_y
    settings.bottom_camera.image_size = lumen.bottom_camera.image_size
    settings.bottom_camera.focal_plane_z = lumen.focal_z
    settings.top_camera.settle_time = 0
    settings.top_camera.pixels_per_mm = lumen.top_camera.pixels_per_mm
    settings.top_camera.flip_y = lumen.top_camera.flip_y
    settings.top_camera.image_size = lumen.top_camera.image_size
    settings.nozzles["left"].offset = Vec2(lumen.left_nozzle.offset)
    settings.nozzles["right"].offset = Vec2(lumen.right_nozzle.offset)
    return settings
