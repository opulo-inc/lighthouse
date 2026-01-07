# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import json

import tomlkit

from glimmer.common import resources
from glimmer.common.geometry import Angle
from glimmer.common.itertools_ext import first

from . import serialization


def test_basic():
    source = resources.path("basic-job.toml")
    job = serialization.load(source)

    assert len(job.parts) == 1
    part = first(job.parts.values())

    assert part.name == "R-0805-330R"
    assert part.light_sensitivity == 0.25
    assert part.size == (2.0, 1.2)
    assert part.thickness == 0.45
    assert part.nozzle == "left"
    assert part.rotation_in_tape == Angle(degrees=0)
    assert part.use_visual_align is True

    assert len(job.feeders) == 1
    feeder = first(job.feeders.values())

    assert feeder.name == "photon:1"
    assert feeder.type == "photon"
    assert feeder.photon_address == 1
    assert feeder.pick_position == (50, 100, 5)
    assert feeder.part == "R-0805-330R"
    assert feeder.feed_distance_mm == 4.0
    assert feeder.is_enabled is True

    assert len(job.boards) == 1
    board = first(job.boards.values())

    assert board.name == "ring-light"
    assert board.position == (300, 200)
    assert board.rotation == Angle(degrees=0)

    assert len(board.fiducials) == 1
    fiducial = first(board.fiducials.values())

    assert fiducial.name == "FID1"
    assert fiducial.position == (15.75, 31.00)
    assert fiducial.diameter == 1
    assert fiducial.light_sensitivity == 0.5
    assert fiducial.board == board
    assert fiducial.is_enabled is True

    assert len(board.placements) == 1
    placement = first(board.placements.values())

    assert placement.name == "R1"
    assert placement.position == (20, 35)
    assert placement.rotation == Angle(degrees=45)
    assert placement.part == "R-0805-330R"
    assert placement.package == "R_0805"
    assert placement.value == "330R"
    assert placement.board == board
    assert placement.is_enabled is True


def test_roundtrip():
    source = resources.path("roundtrip-job.toml")
    original_tomldata = tomlkit.loads(source.read_text()).unwrap()

    loaded = serialization.load(source)

    assert loaded.parts
    assert loaded.boards
    assert loaded.feeders

    destructured = serialization.destructure(loaded)

    # Using sanitize and round to avoid issues with comparing slightly different representations of numbers
    # (1.0 vs 1, for example)
    actual = _sanitize_and_round(destructured)
    expected = _sanitize_and_round(original_tomldata)

    assert actual == expected


def _sanitize_and_round(data):
    return json.loads(json.dumps(data), parse_float=lambda v: int(float(v)))
