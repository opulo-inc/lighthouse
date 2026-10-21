# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Annotated, Any, Final, Literal

from pydantic import Field

from glimmer.common.geometry import Angle, Vec2, Vec3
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
    def save(self) -> None:
        with self.ctx() as svc:
            return svc.save()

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

    @rpc.method
    def set_feeder_enabled(self, *, feeder_name: str, enabled: bool):
        with self.ctx() as svc:
            svc.set_feeder_enabled(
                feeder_name=feeder_name,
                is_enabled=enabled,
            )

    @rpc.method
    def set_feeder_part(self, *, feeder_name: str, part_name: str):
        with self.ctx() as svc:
            svc.set_feeder_part(
                feeder_name=feeder_name,
                part_name=part_name,
            )

    @rpc.method
    def set_feeder_pick_position(self, *, feeder_name: str, pick_position: Vec3):
        with self.ctx() as svc:
            svc.set_feeder_pick_position(
                feeder_name=feeder_name,
                pick_position=pick_position,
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


class BaseFeeder(Schema, frozen=True):
    name: str
    part: str | None
    position: Vec3 | None
    rotation: Angle
    nozzle: str
    rotation_in_tape: Angle
    is_enabled: bool
    is_initialized: bool
    is_confirmed: bool
    has_valid_config: bool
    is_ready_for_preflight: bool
    is_ready_for_flight: bool

    @classmethod
    def from_model_kwargs(cls, feeder: m.Feeder) -> Mapping[str, Any]:
        return dict(
            name=feeder.name,
            part=feeder.part,
            position=feeder.position,
            rotation=feeder.rotation,
            nozzle=feeder.nozzle,
            rotation_in_tape=feeder.rotation_in_tape,
            is_enabled=feeder.is_enabled,
            is_initialized=feeder.is_initialized,
            is_confirmed=feeder.is_confirmed,
            has_valid_config=feeder.has_valid_config,
            is_ready_for_preflight=feeder.is_ready_for_preflight,
            is_ready_for_flight=feeder.is_ready_for_flight,
        )


class UnknownFeeder(BaseFeeder, frozen=True):
    type: Literal["unknown"] = "unknown"

    @classmethod
    def from_model(cls, feeder: m.BaseFeeder):
        return cls(
            **BaseFeeder.from_model_kwargs(feeder),
        )


class DogtreatFeeder(BaseFeeder, frozen=True):
    type: Literal["dogtreat"] = "dogtreat"

    @classmethod
    def from_model(cls, feeder: m.DogtreatFeeder):
        return cls(
            **BaseFeeder.from_model_kwargs(feeder),
        )


class PhotonFeeder(BaseFeeder, frozen=True):
    type: Literal["photon"] = "photon"
    photon_address: int | None
    feed_distance_mm: int

    @classmethod
    def from_model(cls, feeder: m.PhotonFeeder):
        return cls(
            photon_address=feeder.photon_address,
            feed_distance_mm=feeder.feed_distance_mm,
            **BaseFeeder.from_model_kwargs(feeder),
        )


class StripFeeder(BaseFeeder, frozen=True):
    type: Literal["strip"] = "strip"

    step_distance: Vec2 | None = None
    total: int = 0
    count: int = 0

    @classmethod
    def from_model(cls, feeder: m.StripFeeder):
        return cls(
            step_distance=feeder.step_distance,
            total=feeder.total,
            count=feeder.count,
            **BaseFeeder.from_model_kwargs(feeder),
        )


class TrayFeeder(BaseFeeder, frozen=True):
    type: Literal["tray"] = "tray"

    minor_step_distance: Vec2 | None = None
    major_step_distance: Vec2 | None = None
    stride: int = 0
    total: int = 0
    count: int = 0

    @classmethod
    def from_model(cls, feeder: m.TrayFeeder):
        return cls(
            minor_step_distance=feeder.minor_step_distance,
            major_step_distance=feeder.major_step_distance,
            stride=feeder.stride,
            total=feeder.total,
            count=feeder.count,
            **BaseFeeder.from_model_kwargs(feeder),
        )


type Feeder = Annotated[
    UnknownFeeder | PhotonFeeder | DogtreatFeeder | StripFeeder | TrayFeeder, Field(discriminator="type")
]


def feeder_from_model(feeder: m.Feeder) -> Feeder:
    match feeder:
        case m.PhotonFeeder():
            return PhotonFeeder.from_model(feeder)
        case m.DogtreatFeeder():
            return DogtreatFeeder.from_model(feeder)
        case m.StripFeeder():
            return StripFeeder.from_model(feeder)
        case m.TrayFeeder():
            return TrayFeeder.from_model(feeder)
        case _:
            return UnknownFeeder.from_model(feeder)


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
    feeders: Sequence[Feeder]
    boards: Sequence[Board]

    @classmethod
    def from_model(cls, job: m.Job):
        return cls.model_construct(
            parts=[Part.from_model(p) for p in job.parts.values()],
            feeders=[feeder_from_model(f) for f in job.feeders.values()],
            boards=[Board.from_model(b) for b in job.boards.values()],
        )


# NOTE: Required because Pydantic is silly
Job.model_rebuild()
Part.model_rebuild()
Board.model_rebuild()
Fiducial.model_rebuild()
Placement.model_rebuild()
