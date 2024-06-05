# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pydantic import Field

from ._base import RegistryTrackedModel
from ._registry import Ref
from .dimensions import Dimension3D
from .scripts import ScriptDefn


class PartDefn(RegistryTrackedModel):
    name: str
    description: str = ""
    package: str = ""
    part_no: str = ""
    dimensions: Dimension3D = Field(default_factory=Dimension3D)

    fields: dict[str, str] = Field(default_factory=dict)

    bottom_vision_script: Ref[ScriptDefn] | None = None


class FiducialDefn(RegistryTrackedModel):
    name: str
    description: str = ""

    top_vision_script: Ref[ScriptDefn] | None = None
