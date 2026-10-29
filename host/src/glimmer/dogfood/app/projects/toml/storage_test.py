# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path

from glimmer.common import resources
from glimmer.common.geometry import Angle
from glimmer.common.itertools_ext import first

from .converters import to_schema
from .storage import decoder, encoder


def test_load():
    source = resources.path("basic-job.toml")
    project = decoder.decode_from(source)

    assert len(project.job.parts) == 1
    part = first(project.job.parts.values())

    assert part.name == "R-0805-330R"
    assert part.light_sensitivity == 0.25
    assert part.size == (2.0, 1.2)
    assert part.thickness == 0.45
    assert part.nozzle == "left"
    assert part.rotation_in_tape == Angle(degrees=0)
    assert part.use_visual_align is True

    assert len(project.feeders) == 1
    feeder = first(project.feeders)

    assert feeder.name == "photon:1"
    assert feeder.type == "photon"
    assert feeder.position == (50, 100, 5)
    assert feeder.rotation == Angle(degrees=45)
    assert feeder.part == "R-0805-330R"
    assert feeder.is_enabled is True
    # assert isinstance(feeder, m.PhotonFeeder)
    # assert feeder.feed_distance_mm == 4.0
    # assert feeder.address == 1

    assert len(project.job.boards) == 1
    board = first(project.job.boards.values())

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


def test_roundtrip(tmp_path: Path):
    source = resources.path("roundtrip-job.toml")
    destination = tmp_path / "out.toml"

    original = source.read_text()
    loaded = decoder.decode_from(source)

    encoder.encode_to(loaded, destination)
    saved = destination.read_text()

    # NOTE: This can be flaky due to BoardPose recalculating board position & rotation from the matrix representation.
    assert saved == original


def test_board_instances():
    source = resources.path("board-instances-job.toml")
    project = decoder.decode_from(source)
    job = project.job

    assert len(job.boards) == 3
    assert list(job.boards.keys()) == ["ring-light", "instance-1", "instance-2"]

    # Check that the instances have different poses but same placements and fiducials
    ring_light = job.boards["ring-light"]

    for instance_name in ["instance-1", "instance-2"]:
        instance = job.boards[instance_name]

        assert instance.position != ring_light.position
        assert instance.rotation != ring_light.rotation

        assert len(instance.fiducials) == len(ring_light.fiducials)
        assert len(instance.placements) == len(ring_light.placements)

    # Check that saving the job preserves instances
    schema = to_schema(project)
    assert len(schema.boards) == 1
    assert len(schema.boards[0].instances) == 2


def test_feeders(tmp_path: Path):
    source = resources.path("feeders-job.toml")
    project = decoder.decode_from(source)

    assert len(project.feeders) == 3

    destination = tmp_path / "out.toml"
    encoder.encode_to(project, destination)

    original = source.read_text()
    saved = destination.read_text()
    assert saved == original
