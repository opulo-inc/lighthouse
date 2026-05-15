# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common import resources
from glimmer.common.result import unwrap

from . import importer


def test_files():
    files = importer.Files()
    files.load(resources.path("v3"))
    assert files.machine is not None
    assert len(files.boards) == 1
    assert len(files.jobs) == 1


def test_machine():
    files = importer.Files()
    files.load(resources.path("v4.1"))
    assert files.machine is not None

    settings = unwrap(importer.settings_from_machine(files.machine))

    pnp = settings.pnp
    assert pnp.park_position == (302.328, 411.916)
    assert pnp.homing_fiducial_position == (218.107, 197.304)
    assert pnp.discard_position == (0, 0)
    assert pnp.staging_plate_z == -5.0
    assert pnp.workplane_z == 5.7
    assert pnp.pick_dwell_time == 0.2
    assert pnp.place_dwell_time == 0.2

    top = settings.pnp.top_camera
    assert top.image_size == (1280, 720)
    assert top.position == (0, 0)
    assert top.pixels_per_mm == 76.59947360841736
    assert top.flip_y is True
    assert top.settle_time == 0.5

    bottom = settings.pnp.bottom_camera
    assert bottom.image_size == (1280, 720)
    assert bottom.position == (218.151, 151.439)
    assert bottom.pixels_per_mm == 27.124422029424842
    assert bottom.flip_y is True
    assert bottom.settle_time == 0.5
    assert bottom.focal_plane_z == 5.7

    assert pnp.nozzles["left"].offset == (-23.444, -64.888)
    assert pnp.nozzles["right"].offset == (23.922, -64.393)
