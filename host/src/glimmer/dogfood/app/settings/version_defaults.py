# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Mapping
from dataclasses import replace
from typing import Final

from glimmer.common.geometry import Vec2, Vec3

from .model import SimplifiedSettings

V2_OVERRIDES: Final = dict(
    axes_limits_high=Vec3(515, 480, 63),
    velocity_mm_s=33.3,
    acceleration_mm_s2=66.6,
    park_position=Vec2(0, 0),
    # TODO: X=-21.5? what's up with that?
    discard_position=Vec2(-21.5, 39.1),
    staging_plate_z=-5,
    workplane_z=15.0,
    left_nozzle_offset=Vec2(-23.352, -70.013),
    right_nozzle_offset=Vec2(23.767, -70.261),
    nominal_homing_fiducial_position=Vec2(218, 177),
    homing_fiducial_hunt_position=Vec2(218, 177),
    top_camera_rotation=180.0,
    top_camera_exposure=84,
    top_camera_pixels_per_mm=73.89986199200773,
    bottom_camera_flip_vertical=True,
    bottom_camera_exposure=112,
    bottom_camera_pixels_per_mm=31.87451132389827,
    # TODO: Is 61.0 correct? That would require the nozzle to move all the way up to be in focus.
    bottom_camera_focal_z=61.0,
    bottom_camera_position=Vec2(217.542, 133.686),
)
V2_SETTINGS: Final[SimplifiedSettings] = replace(SimplifiedSettings.create_default(), **V2_OVERRIDES)

V3_OVERRIDES: Final = dict(
    velocity_mm_s=200,
    acceleration_mm_s2=1000,
    park_position=Vec2(0, 0),
    discard_position=Vec2(27.896, 39.282),
    staging_plate_z=-5,
    workplane_z=4.5,
    left_nozzle_offset=Vec2(-22.811, -73.162),
    right_nozzle_offset=Vec2(24.016, -72.561),
    nominal_homing_fiducial_position=Vec2(218, 187),
    homing_fiducial_hunt_position=Vec2(218, 187),
    top_camera_rotation=180.0,
    top_camera_exposure=251,
    top_camera_pixels_per_mm=77.39947066502012,
    bottom_camera_flip_vertical=True,
    bottom_camera_exposure=333,
    bottom_camera_pixels_per_mm=29.41176470588235,
    bottom_camera_position=Vec2(218.175, 143.524),
)

V3_SETTINGS: Final[SimplifiedSettings] = replace(SimplifiedSettings.create_default(), **V3_OVERRIDES)

V4_OVERRIDES: Final = dict(
    velocity_mm_s=200.0,
    acceleration_mm_s2=1000.0,
    park_position=Vec2(302, 412),
    discard_position=Vec2(27.896, 39.282),
    workplane_z=4.5,
    left_nozzle_offset=Vec2(-23.444, -64.888),
    right_nozzle_offset=Vec2(23.922, -64.393),
    nominal_homing_fiducial_position=Vec2(218, 197),
    homing_fiducial_hunt_position=Vec2(218, 197),
    top_camera_rotation=180.0,
    top_camera_exposure=156,
    top_camera_pixels_per_mm=76.59947360841736,
    bottom_camera_flip_vertical=True,
    bottom_camera_exposure=156,
    bottom_camera_pixels_per_mm=27.124422029424842,
    bottom_camera_focal_z=5.5,
    bottom_camera_position=Vec2(218.151, 151.439),
)

V4_SETTINGS: Final[SimplifiedSettings] = replace(SimplifiedSettings.create_default(), **V4_OVERRIDES)

V4_1_OVERRIDES: Final = dict(
    velocity_mm_s=200.0,
    acceleration_mm_s2=1000.0,
    park_position=Vec2(302, 412),
    discard_position=Vec2(27.896, 39.282),
    workplane_z=5.7,
    left_nozzle_offset=Vec2(-23.444, -64.888),
    right_nozzle_offset=Vec2(23.922, -64.393),
    nominal_homing_fiducial_position=Vec2(218, 197),
    homing_fiducial_hunt_position=Vec2(218, 197),
    top_camera_rotation=180.0,
    top_camera_exposure=156,
    top_camera_pixels_per_mm=76.59947360841736,
    bottom_camera_flip_vertical=True,
    bottom_camera_exposure=156,
    bottom_camera_pixels_per_mm=27.124422029424842,
    bottom_camera_focal_z=5.7,
    bottom_camera_position=Vec2(218.151, 151.439),
)

V4_1_SETTINGS: Final[SimplifiedSettings] = replace(SimplifiedSettings.create_default(), **V4_1_OVERRIDES)

LATEST_OVERRIDES = V4_1_OVERRIDES
LATEST_SETTINGS: Final[SimplifiedSettings] = V4_1_SETTINGS


OVERRIDES: Final[Mapping[str, Mapping]] = {
    "v2": V2_OVERRIDES,
    "v3": V3_OVERRIDES,
    "v4": V4_OVERRIDES,
    "v4_1": V4_1_OVERRIDES,
    "latest": LATEST_OVERRIDES,
}

SETTINGS: Final[Mapping[str, SimplifiedSettings]] = {
    "v2": V2_SETTINGS,
    "v3": V3_SETTINGS,
    "v4": V4_SETTINGS,
    "v4_1": V4_1_SETTINGS,
    "latest": LATEST_SETTINGS,
}
