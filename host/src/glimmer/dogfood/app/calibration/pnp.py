# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.geometry import Vec3
from glimmer.pnp import PickAndPlace

from .model import Calibration

# TODO: HACK: This is largely working around PickAndPlace's settings and should be removed once PickAndPlace has been
# revised to integrate more cleanly with the rest of the app.


def from_pnp(pnp: PickAndPlace) -> Calibration:
    settings = pnp.settings
    return Calibration(
        nominal_visual_home_position=settings.homing_fiducial_position,
        bottom_camera_position=Vec3(settings.bottom_camera.position, settings.bottom_camera.focal_plane_z),
        bottom_camera_pixels_per_mm=settings.bottom_camera.pixels_per_mm,
        primary_nozzle_offset=Vec3(settings.nozzles["left"].offset, 0),
        secondary_nozzle_offset=Vec3(settings.nozzles["right"].offset, 0),
        workplane_z=settings.workplane_z,
    )


def to_pnp(calibration: Calibration, pnp: PickAndPlace):
    settings = pnp.settings
    settings.homing_fiducial_position = calibration.nominal_visual_home_position
    settings.bottom_camera.position = calibration.bottom_camera_position.xy
    settings.bottom_camera.focal_plane_z = calibration.bottom_camera_position.z
    settings.bottom_camera.pixels_per_mm = calibration.bottom_camera_pixels_per_mm
    settings.nozzles["left"].offset = calibration.primary_nozzle_offset.xy
    settings.nozzles["right"].offset = calibration.secondary_nozzle_offset.xy
    settings.workplane_z = calibration.workplane_z
