# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Sequence
from typing import Literal

from pydantic import AliasChoices, BaseModel, Field

from glimmer.common.geometry import Angle, Vec2, Vec3


class Schema(
    BaseModel,
    extra="allow",
):
    pass


class Job(Schema):
    parts: Sequence[Part] = Field(default_factory=list, exclude_if=lambda v: not v)
    feeders: Sequence[Feeder] = Field(default_factory=list, exclude_if=lambda v: not v)
    boards: Sequence[Board] = Field(default_factory=list, exclude_if=lambda v: not v)


class Part(Schema):
    name: str
    thickness: float
    size: Vec2 | float
    nozzle: Literal["left", "right"] = "left"
    light_sensitivity: float = 0.5
    use_visual_align: bool = True
    rotation_in_tape: Angle = Angle()


class Feeder(Schema):
    name: str
    is_enabled: bool = True

    part: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "part",
            "part_name",
        ),
    )
    pick_position: Vec3 | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "pick_position",
            "pick_xyz",
        ),
    )
    rotation: Angle = Field(
        default=Angle(),
    )
    feed_distance_mm: int = 0

    type: Literal["photon", "dogtreat"] = "photon"
    photon_address: int = -1


class Board(Schema):
    name: str = ""
    is_enabled: bool = True

    position: Vec2 | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "position",
            "rough_position",
        ),
    )
    rotation: Angle | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "rotation",
            "rough_rotation",
        ),
    )

    fiducials: Sequence[Fiducial] = Field(default_factory=list)
    placements: Sequence[Placement] = Field(default_factory=list)
    instances: Sequence[BoardInstance] = Field(
        default_factory=list,
        exclude_if=lambda v: not v,
    )


class BoardInstance(Schema):
    name: str = ""
    is_enabled: bool = True
    position: Vec2 | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "position",
            "rough_position",
        ),
    )
    rotation: Angle | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "rotation",
            "rough_rotation",
        ),
    )


class Fiducial(Schema):
    name: str = Field(
        validation_alias=AliasChoices(
            "name",
            "reference",
        ),
    )
    position: Vec2
    is_enabled: bool = True
    light_sensitivity: float = 0.5
    diameter: float = 1.0


class Placement(Schema):
    name: str = Field(
        validation_alias=AliasChoices(
            "name",
            "reference",
        ),
    )
    value: str
    position: Vec2
    rotation: Angle
    package: str | None = None
    part: str | None = Field(
        default=None,
        validation_alias=AliasChoices(
            "part",
            "part_name",
        ),
    )
    is_enabled: bool = True
