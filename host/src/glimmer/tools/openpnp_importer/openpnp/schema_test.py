# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common import resources
from glimmer.common.result import unwrap

from .schema import load_board, load_job, load_machine


def test_load_machine():
    config = unwrap(load_machine(resources.path("v4.1/machine.xml")))

    assert len(config.heads) == 1

    head = config.heads[0]
    assert head.name == "H1"

    assert head.park_location.x == 302.328
    assert head.park_location.y == 411.916
    assert head.park_location.z == 0
    assert head.homing_fiducial_location.x == 218.107
    assert head.homing_fiducial_location.y == 197.304
    assert head.homing_fiducial_location.z == 0
    assert head.calibration_primary_fiducial_location is not None
    assert head.calibration_primary_fiducial_location.x == 217.287
    assert head.calibration_primary_fiducial_location.y == 196.534
    assert head.calibration_primary_fiducial_location.z == 5.7

    assert len(head.nozzles) == 2
    nozzle1 = head.nozzles[0]
    assert nozzle1.name == "N1"
    assert nozzle1.head_offsets.x == -23.444
    assert nozzle1.head_offsets.y == -64.888
    assert nozzle1.head_offsets.z == 0
    nozzle2 = head.nozzles[1]
    assert nozzle2.name == "N2"
    assert nozzle2.head_offsets.x == 23.922
    assert nozzle2.head_offsets.y == -64.393
    assert nozzle2.head_offsets.z == 0

    assert len(head.cameras) == 1
    head_camera = head.cameras[0]
    assert head_camera.name == "Top"
    assert head_camera.looking == "Down"
    assert head_camera.settle_time_ms == 1000
    assert head_camera.flip_x is True
    assert head_camera.flip_y is True
    assert head_camera.units_per_pixel is not None
    assert head_camera.units_per_pixel.x == 0.01302083
    assert head_camera.units_per_pixel.y == 0.01308901
    assert head_camera.default_z == 15
    assert head_camera.camera_matrix is not None
    assert head_camera.camera_matrix == (
        3321.224957982696,
        0.0,
        656.0276769509783,
        0.0,
        3318.0980627242334,
        535.8314959991486,
        0.0,
        0.0,
        1.0,
    )
    assert head_camera.distortion_coefficients is not None
    assert head_camera.distortion_coefficients == (
        -0.8423275049564368,
        0.35630646929727794,
        -0.060435393023392556,
        8.411820254502008e-4,
        -75.37212376225311,
    )
    assert head_camera.back_light_compensation == 0
    assert head_camera.brightness == 0
    assert head_camera.contrast == 30
    assert head_camera.exposure == 1
    assert head_camera.gain == 0
    assert head_camera.gamma == 72
    assert head_camera.hue == 1
    assert head_camera.power_line_frequency == 1
    assert head_camera.saturation == 64
    assert head_camera.sharpness == 0
    assert head_camera.white_balance == 2800

    assert len(config.cameras) == 1
    bottom_camera = config.cameras[0]
    assert bottom_camera.name == "Bottom"
    assert bottom_camera.looking == "Up"
    assert bottom_camera.settle_time_ms == 500
    assert bottom_camera.flip_x is True
    assert bottom_camera.flip_y is False
    assert bottom_camera.units_per_pixel is not None
    assert bottom_camera.units_per_pixel.x == 0.03669725
    assert bottom_camera.units_per_pixel.y == 0.03703704
    assert bottom_camera.default_z == 61
    assert bottom_camera.head_offsets.x == 218.151
    assert bottom_camera.head_offsets.y == 151.439
    assert bottom_camera.head_offsets.z == 5.7
    assert bottom_camera.camera_matrix is not None
    assert bottom_camera.camera_matrix == (
        2111.355587855576,
        0.0,
        605.0663860340355,
        0.0,
        2128.668185693804,
        413.20408953641106,
        0.0,
        0.0,
        1.0,
    )
    assert bottom_camera.distortion_coefficients is not None
    assert bottom_camera.distortion_coefficients == (
        -0.5565173610469634,
        3.689515183932293,
        0.002168674251511894,
        0.0014021484087115958,
        -16.910503058680863,
    )
    assert bottom_camera.back_light_compensation == 0
    assert bottom_camera.brightness == 0
    assert bottom_camera.contrast == 30
    assert bottom_camera.exposure == 1
    assert bottom_camera.gain == 0
    assert bottom_camera.gamma == 100
    assert bottom_camera.hue == 1
    assert bottom_camera.power_line_frequency == 1
    assert bottom_camera.saturation == 64
    assert bottom_camera.sharpness == 0
    assert bottom_camera.white_balance == 4000


def test_load_board():
    config = unwrap(load_board(resources.path("v3/ftp.board.xml")))

    assert config.name == "ftp"
    assert config.dimensions.x == 0
    assert config.dimensions.y == 0
    assert config.dimensions.z == 0
    assert config.dimensions.rotation == 0

    assert len(config.placements) == 83

    placement = config.placements[0]
    assert placement.id == "D1"
    assert placement.part_id == "LED_0603_1608Metric-LED_Small"
    assert placement.side == "Top"
    assert placement.type == "Placement"
    assert placement.enabled is True
    assert placement.location.x == 37.5
    assert placement.location.y == 47.5
    assert placement.location.z == 0
    assert placement.location.rotation == 0


def test_load_job():
    config = unwrap(load_job(resources.path("v3/ftp.job.xml")))

    assert len(config.boards) == 1

    board = config.boards[0]

    assert board.side == "Top"
    assert board.id == "Brd1"
    assert board.file_name is not None
    assert board.location.x == 12
    assert board.location.y == 12
    assert board.location.z == 0
    assert board.location.rotation == 90
