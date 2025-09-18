# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Adapters for integrating preflight with `glimmer.pnp`."""

from __future__ import annotations

from glimmer.common.geometry.vec3 import Vec3
from glimmer.pnp.pnp import PickAndPlace

from .types import (
    NozzleXY,
    NozzleXYZ,
    VisualHome,
)


def create_visual_home(pnp: PickAndPlace) -> VisualHome:
    return VisualHome(
        position=pnp.settings.homing_fiducial_position,
    )


def create_primary_nozzle(pnp: PickAndPlace) -> NozzleXYZ:
    offset = pnp.settings.nozzles["left"].offset
    homing_fiducial_position = Vec3(pnp.settings.homing_fiducial_position, pnp.settings.workplane_z)

    return NozzleXYZ.create_from_reference_and_offset(
        name="left",
        reference_position=homing_fiducial_position,
        offset=offset,
    )


def create_secondary_nozzle(pnp: PickAndPlace) -> NozzleXY:
    offset = pnp.settings.nozzles["right"].offset
    bottom_camera_position = pnp.bottom_camera_position()

    return NozzleXY.create_from_reference_and_offset(
        name="right",
        reference_position=bottom_camera_position,
        offset=offset,
    )
