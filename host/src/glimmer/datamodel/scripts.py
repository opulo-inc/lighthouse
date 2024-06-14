# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Literal

from .base import RegistryTrackedModel


class ScriptDefn(RegistryTrackedModel):
    kind: Literal["ScriptDefn"] = "ScriptDefn"

    name: str
    code: str
