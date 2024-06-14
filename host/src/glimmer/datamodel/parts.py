# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Literal

from pydantic import Field

from .base import RegistryTrackedModel
from .dimensions import Dimension3D
from .registry import Ref
from .scripts import ScriptDefn


class PartDefn(RegistryTrackedModel):
    kind: Literal["PartDefn"] = "PartDefn"

    name: str
    description: str = ""
    package: str = ""
    part_no: str = ""
    dimensions: Dimension3D = Field(default_factory=Dimension3D)

    fields: dict[str, str] = Field(default_factory=dict)

    bottom_vision_script: Ref[ScriptDefn] | None = None


class FiducialDefn(RegistryTrackedModel):
    kind: Literal["FiducialDefn"] = "FiducialDefn"

    name: str
    description: str = ""

    top_vision_script: Ref[ScriptDefn] | None = None
