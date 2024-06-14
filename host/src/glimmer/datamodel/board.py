# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Literal, override

from pydantic import Field
from ulid import ULID

from .base import BaseModel, RegistryTrackedModel
from .dimensions import SidedLocation2D
from .parts import FiducialDefn, PartDefn
from .registry import Ref


class BoardPartDefn(RegistryTrackedModel):
    kind: Literal["BoardPartDefn"] = "BoardPartDefn"

    part: Ref[PartDefn] | None = None

    location: SidedLocation2D

    # TODO: Maybe combine all these in fields?
    reference: str
    value: str
    package: str
    do_not_place: bool = False
    fields: dict[str, str] = Field(default_factory=dict)

    @override
    def __ref_repr__(self) -> str:
        return f"{self.reference}"


class BoardFiducialDefn(RegistryTrackedModel):
    kind: Literal["BoardFiducialDefn"] = "BoardFiducialDefn"

    fiducial: Ref[FiducialDefn] | None = None

    location: SidedLocation2D

    reference: str
    value: str
    package: str
    fields: dict[str, str] = Field(default_factory=dict)

    @override
    def __ref_repr__(self) -> str:
        return f"{self.reference}"


class BoardDefn(RegistryTrackedModel):
    kind: Literal["BoardDefn"] = "BoardDefn"

    name: str
    description: str = ""
    part_defns: dict[ULID, BoardPartDefn] = Field(default_factory=dict)
    fiducial_defns: dict[ULID, BoardFiducialDefn] = Field(default_factory=dict)


class BoardPart(BaseModel):
    kind: Literal["BoardPart"] = "BoardPart"

    defn: Ref[BoardPartDefn]
    enabled: bool = True


class BoardFiducial(BaseModel):
    kind: Literal["BoardFiducial"] = "BoardFiducial"

    defn: Ref[BoardFiducialDefn]
    enabled: bool = True


class Board(RegistryTrackedModel):
    kind: Literal["Board"] = "Board"

    defn: Ref[BoardDefn]
    location: SidedLocation2D
    enabled: bool = True
    parts: list[BoardPart] = Field(default_factory=list)
    fiducials: list[BoardFiducial] = Field(default_factory=list)
