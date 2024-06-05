# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pydantic import Field

from ._base import CURRENT_FORMAT_VERSION, BaseModel, RegistryTrackedModel
from .board import Board, BoardDefn
from .parts import FiducialDefn, PartDefn
from .scripts import ScriptDefn


class Project(RegistryTrackedModel):
    name: str = "new project"

    part_defns: list[PartDefn] = Field(default_factory=list)
    fiducial_defns: list[FiducialDefn] = Field(default_factory=list)
    board_defns: list[BoardDefn] = Field(default_factory=list)
    script_defns: list[ScriptDefn] = Field(default_factory=list)

    boards: list[Board] = Field(default_factory=list)


class ProjectFile(BaseModel):
    version: str = CURRENT_FORMAT_VERSION
    project: Project
