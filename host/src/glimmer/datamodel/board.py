# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import override

from pydantic import Field
from ulid import ULID

from ._base import BaseModel, RegistryTrackedModel
from ._registry import Ref
from .dimensions import SidedLocation2D
from .parts import FiducialDefn, PartDefn


class BoardPartDefn(RegistryTrackedModel):
    part: Ref[PartDefn] | None = None

    location: SidedLocation2D

    do_not_place: bool = False
    reference: str
    value: str
    package: str
    fields: dict[str, str] = Field(default_factory=dict)

    @override
    def __ref_repr__(self) -> str:
        return f"{self.reference}"


class BoardFiducialDefn(RegistryTrackedModel):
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
    name: str
    description: str = ""
    part_defns: list[BoardPartDefn] = Field(default_factory=list)
    fiducial_defns: list[BoardFiducialDefn] = Field(default_factory=list)


class BoardPart(BaseModel):
    defn: Ref[BoardPartDefn]
    enabled: bool = True
    placed: bool = False


class BoardFiducial(BaseModel):
    defn: Ref[BoardFiducialDefn]
    enabled: bool = True
    located: bool = False


class Board(BaseModel):
    ulid: ULID = Field(default_factory=ULID)
    defn: Ref[BoardDefn]
    location: SidedLocation2D
    enabled: bool = True
    parts: list[BoardPart] = Field(default_factory=list)
    fiducials: list[BoardFiducial] = Field(default_factory=list)
