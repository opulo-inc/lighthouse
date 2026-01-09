# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence

from glimmer.common.geometry import Angle, Vec2, Vec3
from glimmer.common.pydantic_ext import pluck_matching_attributes
from glimmer.common.schema import Schema

from . import models as m

# NOTE: Sequence is used over Mapping to preserve order, the client can reconstruct a mapping if needed.
# NOTE: model_construct is used over model_validate to avoid overhead with validating known-good data.


class Job(Schema, frozen=True):
    parts: Sequence[Part]
    feeders: Sequence[Feeder]
    boards: Sequence[Board]

    @classmethod
    def from_model(cls, job: m.Job):
        return cls.model_construct(
            parts=[Part.from_model(p) for p in job.parts.values()],
            feeders=[Feeder.from_model(f) for f in job.feeders.values()],
            boards=[Board.from_model(b) for b in job.boards.values()],
        )


class Part(Schema, frozen=True):
    name: str
    thickness: float
    size: Vec2
    nozzle: str
    light_sensitivity: float
    rotation_in_tape: Angle
    use_visual_align: bool

    @classmethod
    def from_model(cls, part: m.Part):
        return cls.model_construct(
            **pluck_matching_attributes(cls, part),
        )


class Feeder(Schema, frozen=True):
    name: str
    part: str | None
    pick_position: Vec3 | None
    feed_distance_mm: int
    type: str
    nozzle: str
    rotation_in_tape: Angle
    photon_address: int | None
    is_enabled: bool
    is_initialized: bool
    is_confirmed: bool
    has_valid_config: bool
    is_ready_for_preflight: bool
    is_ready_for_flight: bool

    @classmethod
    def from_model(cls, feeder: m.Feeder):
        return cls.model_construct(
            **pluck_matching_attributes(cls, feeder),
        )


class Board(Schema, frozen=True):
    name: str
    is_enabled: bool
    position: Vec2
    rotation: Angle
    is_pose_confirmed: bool
    fiducials: Sequence[Fiducial]
    placements: Sequence[Placement]

    @classmethod
    def from_model(cls, board: m.Board):
        values = pluck_matching_attributes(
            cls,
            board,
            exclude={
                "fiducials",
                "placements",
            },
        )

        return cls.model_construct(
            **values,
            fiducials=[Fiducial.from_model(f) for f in board.fiducials.values()],
            placements=[Placement.from_model(p) for p in board.placements.values()],
        )


class Fiducial(Schema, frozen=True):
    board_name: str
    name: str
    is_enabled: bool
    position: Vec2
    light_sensitivity: float
    diameter: float
    world_position: Vec2

    @classmethod
    def from_model(cls, fiducial: m.Fiducial):
        return cls.model_construct(
            **pluck_matching_attributes(cls, fiducial),
            board_name=fiducial.board.name,
            world_position=fiducial.pose.world_position,
        )


class Placement(Schema, frozen=True):
    board_name: str
    name: str
    is_enabled: bool
    part: str | None
    nozzle: str | None
    position: Vec2
    rotation: Angle
    value: str | None
    package: str | None
    is_placeable: bool
    world_position: Vec2
    world_rotation: Angle

    @classmethod
    def from_model(cls, placement: m.Placement):
        return cls.model_construct(
            **pluck_matching_attributes(cls, placement),
            board_name=placement.board.name,
            world_position=placement.pose.world_position,
            world_rotation=placement.pose.world_rotation,
        )


# NOTE: Required because Pydantic is silly
Job.model_rebuild()
Part.model_rebuild()
Feeder.model_rebuild()
Board.model_rebuild()
Fiducial.model_rebuild()
Placement.model_rebuild()
