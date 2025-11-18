# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Sequence
from functools import partial

from glimmer.common.geometry import Angle, Vec2
from glimmer.dogfood.app.job import job as m
from glimmer.pnp.board_pose import BoardPose

from . import schema as s

# NOTE: Most of these conversion functions are obviously not typesafe, but we do have round-trip tests to verify
# that things don't break when we change fields.


def job_from_schema(schema: s.Job) -> m.Job:
    parts = _convert_sequence_items_to_dict(
        schema.parts,
        part_from_schema,
        lambda p: p.name,
    )
    feeders = _convert_sequence_items_to_dict(
        schema.feeders,
        feeder_from_schema,
        lambda f: f.name,
    )
    boards = _convert_sequence_items_to_dict(
        schema.boards,
        board_from_schema,
        lambda b: b.name,
    )

    return m.Job(
        parts=parts,
        feeders=feeders,
        boards=boards,
    )


def job_to_schema(job: m.Job) -> s.Job:
    return s.Job(
        parts=[part_to_schema(p) for p in job.parts.values()],
        feeders=[feeder_to_schema(f) for f in job.feeders.values()],
        boards=[board_to_schema(b) for b in job.boards.values()],
    )


def part_from_schema(schema: s.Part) -> m.Part:
    match schema.size:
        case Vec2() as size:
            pass
        case _ as diameter:
            size = Vec2(diameter, diameter)

    kwargs = dict(schema)
    kwargs["size"] = size

    return m.Part(**kwargs)


def part_to_schema(part: m.Part) -> s.Part:
    return s.Part.model_validate(part, from_attributes=True)


def board_from_schema(schema: s.Board) -> m.Board:
    pose = BoardPose.create_from_position_and_rotation(
        position=schema.position or Vec2(),
        rotation=schema.rotation or Angle(),
    )

    board = m.Board(
        name=schema.name,
        is_enabled=schema.is_enabled,
        pose=pose,
    )

    board.fiducials = _convert_sequence_items_to_dict(
        schema.fiducials,
        partial(fiducial_from_schema, board),
        lambda f: f.name,
    )
    board.placements = _convert_sequence_items_to_dict(
        schema.placements,
        partial(placement_from_schema, board),
        lambda p: p.name,
    )

    return board


def board_to_schema(board: m.Board) -> s.Board:
    return s.Board(
        name=board.name,
        is_enabled=board.is_enabled,
        position=board.pose.world_position,
        rotation=board.pose.world_rotation,
        fiducials=[fiducial_to_schema(f) for f in board.fiducials.values()],
        placements=[placement_to_schema(p) for p in board.placements.values()],
    )


def feeder_from_schema(schema: s.Feeder) -> m.Feeder:
    kwargs = dict(schema)
    return m.Feeder(**kwargs)


def feeder_to_schema(feeder: m.Feeder) -> s.Feeder:
    return s.Feeder.model_validate(feeder, from_attributes=True)


def fiducial_from_schema(board: m.Board, schema: s.Fiducial) -> m.Fiducial:
    kwargs = dict(schema)
    return m.Fiducial(board=board, **kwargs)


def fiducial_to_schema(fiducial: m.Fiducial) -> s.Fiducial:
    return s.Fiducial.model_validate(fiducial, from_attributes=True)


def placement_from_schema(board: m.Board, schema: s.Placement) -> m.Placement:
    kwargs = dict(schema)
    return m.Placement(board=board, **kwargs)


def placement_to_schema(placement: m.Placement) -> s.Placement:
    return s.Placement.model_validate(placement, from_attributes=True)


def _convert_sequence_items_to_dict[InT, OutT](
    seq: Sequence[InT], converter: Callable[[InT], OutT], key: Callable[[OutT], str]
) -> dict[str, OutT]:
    return {key(o): o for o in (converter(i) for i in seq)}
