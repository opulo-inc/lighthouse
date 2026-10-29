# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass
from typing import Final

from glimmer.common.geometry import Angle, Vec2
from glimmer.common.schema import Schema
from glimmer.dogfood.app.service_context import IServiceContext
from glimmer.dogfood.common import rpc

from . import models as m
from .service import IReadOnlyService, Service


@rpc.controller(prefix="job")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    ctx: Final[IServiceContext[Service]]
    ro_ctx: Final[IServiceContext[IReadOnlyService]]

    @rpc.notifier
    def changed(self, notify):
        with self.ro_ctx() as svc:
            notify(Job.from_model(svc.get()))

            def handle_changed(job: m.Job):
                notify(Job.from_model(job))

            return svc.on_changed(handle_changed)

    @rpc.method
    async def get(self) -> Job:
        with self.ro_ctx() as svc:
            return Job.from_model(svc.get())

    @rpc.method
    def set_board_enabled(self, *, board_name: str, enabled: bool):
        with self.ctx() as svc:
            svc.set_board_enabled(
                board_name=board_name,
                is_enabled=enabled,
            )

    @rpc.method
    def set_fiducial_enabled(self, *, board_name: str, fiducial_name: str, enabled: bool):
        with self.ctx() as svc:
            svc.set_fiducial_enabled(
                board_name=board_name,
                fiducial_name=fiducial_name,
                is_enabled=enabled,
            )

    @rpc.method
    def set_placement_enabled(self, *, board_name: str, placement_name: str, enabled: bool):
        with self.ctx() as svc:
            svc.set_placement_enabled(
                board_name=board_name,
                placement_name=placement_name,
                is_enabled=enabled,
            )


# NOTE: Sequence is used over Mapping to preserve order, the client can reconstruct a mapping if needed.
# NOTE: model_construct is used over model_validate to avoid overhead with validating known-good data.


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
        return cls(
            name=part.name,
            thickness=part.thickness,
            size=part.size,
            nozzle=part.nozzle,
            light_sensitivity=part.light_sensitivity,
            rotation_in_tape=part.rotation_in_tape,
            use_visual_align=part.use_visual_align,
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
        return cls(
            name=board.name,
            is_enabled=board.is_enabled,
            position=board.position,
            rotation=board.rotation,
            is_pose_confirmed=board.is_pose_confirmed,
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
        return cls(
            name=fiducial.name,
            is_enabled=fiducial.is_enabled,
            position=fiducial.position,
            light_sensitivity=fiducial.light_sensitivity,
            diameter=fiducial.diameter,
            board_name=fiducial.board.name,
            world_position=fiducial.pose.world_position,
        )


class Placement(Schema, frozen=True):
    board_name: str
    name: str
    is_enabled: bool
    part: str | None
    nozzle: str | None
    value: str | None
    package: str | None

    position: Vec2
    rotation: Angle
    world_position: Vec2
    world_rotation: Angle

    is_placeable: bool

    @classmethod
    def from_model(cls, placement: m.Placement):
        return cls(
            name=placement.name,
            is_enabled=placement.is_enabled,
            part=placement.part,
            nozzle=placement.nozzle,
            value=placement.value,
            package=placement.package,
            is_placeable=placement.is_placeable,
            board_name=placement.board.name,
            position=placement.position,
            rotation=placement.rotation,
            world_position=placement.pose.world_position,
            world_rotation=placement.pose.world_rotation,
        )


class Job(Schema, frozen=True):
    parts: Sequence[Part]
    boards: Sequence[Board]

    @classmethod
    def from_model(cls, job: m.Job):
        return cls.model_construct(
            parts=[Part.from_model(p) for p in job.parts.values()],
            boards=[Board.from_model(b) for b in job.boards.values()],
        )


# NOTE: Required because Pydantic is silly
Job.model_rebuild()
Part.model_rebuild()
Board.model_rebuild()
Fiducial.model_rebuild()
Placement.model_rebuild()
