# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import override

from glimmer.common.geometry import Angle, Vec2
from glimmer.dogfood.app.feeders import service as feeders_m
from glimmer.dogfood.app.job import models as job_m
from glimmer.dogfood.app.projects.model import Project
from glimmer.dogfood.common.toml import IConverter
from glimmer.pnp.board_pose import BoardPose

from . import schema as s


class Converter(IConverter[Project]):
    @override
    def destructure(self, value):
        return to_schema(value).model_dump(exclude_none=True)

    @override
    def restructure(self, data):
        return from_schema(s.Project.model_validate(data))


def from_schema(schema: s.Project) -> Project:
    job = job_m.Job()

    for p in schema.parts:
        part_from_schema(job, p)

    feeders = [feeder_from_schema(f) for f in schema.feeders]

    for b in schema.boards:
        board_from_schema(job, schema=b)
        board_instances_from_schema(job, b)

    return Project(job=job, feeders=feeders)


def to_schema(project: Project) -> s.Project:
    job = project.job
    feeders = project.feeders
    boards = {}
    board_instances = []

    # NOTE: This is done in two passes just in case a board instance appears before the board it references.
    for board in job.boards.values():
        match board_to_schema(board):
            case s.Board() as b:
                boards[b.name] = b
            case (instance_of, s.BoardInstance() as b):
                board_instances.append((instance_of, b))

    for instance_of, instance in board_instances:
        if instance_of not in boards:
            msg = f"board instance '{instance.name}' references unknown board '{instance_of}'"
            raise ValueError(msg)
        boards[instance_of].instances.append(instance)

    return s.Project(
        parts=[part_to_schema(p) for p in job.parts.values()],
        feeders=[feeder_to_schema(f) for f in feeders],
        boards=list(boards.values()),
    )


def part_from_schema(job: job_m.Job, schema: s.Part) -> job_m.Part:
    match schema.size:
        case Vec2() as size:
            pass
        case _ as diameter:
            size = Vec2(diameter, diameter)

    kwargs = dict(schema)
    kwargs["size"] = size

    return job_m.Part(job=job, **kwargs)


def part_to_schema(part: job_m.Part) -> s.Part:
    return s.Part.model_validate(part, from_attributes=True)


def feeder_from_schema(schema: s.Feeder) -> feeders_m.Feeder:
    kwargs = dict(schema)
    kwargs.pop("type", None)

    match schema:
        case s.PhotonFeeder():
            return feeders_m.photon.PhotonFeeder(**kwargs)
        case s.StripFeeder():
            return feeders_m.strip.StripFeeder(**kwargs)
        # case s.TrayFeeder():
        #     return m.TrayFeeder(job=job, **kwargs)
        # case s.DogtreatFeeder():
        #     return feedersm.dogtreat.Feeder(job=job, **kwargs)
        case s.UnknownFeeder() | _:
            msg = f"Unknown feeder: {schema!r}"
            raise ValueError(msg)


def feeder_to_schema(feeder: feeders_m.Feeder) -> s.Feeder:
    match feeder:
        case feeders_m.photon.PhotonFeeder():
            return s.PhotonFeeder.model_validate(feeder, from_attributes=True)
        case feeders_m.strip.StripFeeder():
            return s.StripFeeder.model_validate(feeder, from_attributes=True)
        # case m.TrayFeeder():
        #     return s.TrayFeeder.model_validate(feeder, from_attributes=True)
        # case m.DogtreatFeeder():
        #     return s.DogtreatFeeder.model_validate(feeder, from_attributes=True)
        case _:
            msg = f"Unknown feeder: {feeder!r}"
            raise ValueError(msg)


def board_from_schema(job: job_m.Job, schema: s.Board) -> job_m.Board:
    pose = BoardPose.create_from_position_and_rotation(
        position=schema.position or Vec2(),
        rotation=schema.rotation or Angle(),
    )

    board = job_m.Board(
        job=job,
        name=schema.name,
        is_enabled=schema.is_enabled,
        pose=pose,
    )

    for f in schema.fiducials:
        fiducial_from_schema(board, f)

    for p in schema.placements:
        placement_from_schema(board, p)

    return board


def board_instances_from_schema(job: job_m.Job, schema: s.Board):
    board = job.boards[schema.name]

    for instance_schema in schema.instances:
        pose = BoardPose.create_from_position_and_rotation(
            position=instance_schema.position or Vec2(),
            rotation=instance_schema.rotation or Angle(),
        )

        board = job_m.Board(
            job=job,
            name=instance_schema.name,
            instance_of=schema.name,
            is_enabled=instance_schema.is_enabled,
            pose=pose,
        )

        for f in schema.fiducials:
            fiducial_from_schema(board, f)

        for p in schema.placements:
            placement_from_schema(board, p)


def board_to_schema(board: job_m.Board) -> s.Board | tuple[str, s.BoardInstance]:
    if board.instance_of is None:
        return s.Board(
            name=board.name,
            is_enabled=board.is_enabled,
            position=board.pose.world_position,
            rotation=board.pose.world_rotation,
            fiducials=[fiducial_to_schema(f) for f in board.fiducials.values()],
            placements=[placement_to_schema(p) for p in board.placements.values()],
        )

    return board.instance_of, s.BoardInstance(
        name=board.name,
        is_enabled=board.is_enabled,
        position=board.pose.world_position,
        rotation=board.pose.world_rotation,
    )


def fiducial_from_schema(board: job_m.Board, schema: s.Fiducial) -> job_m.Fiducial:
    kwargs = dict(schema)
    return job_m.Fiducial(board=board, **kwargs)


def fiducial_to_schema(fiducial: job_m.Fiducial) -> s.Fiducial:
    return s.Fiducial.model_validate(fiducial, from_attributes=True)


def placement_from_schema(board: job_m.Board, schema: s.Placement) -> job_m.Placement:
    kwargs = dict(schema)
    return job_m.Placement(board=board, **kwargs)


def placement_to_schema(placement: job_m.Placement) -> s.Placement:
    return s.Placement.model_validate(placement, from_attributes=True)
