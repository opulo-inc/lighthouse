# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Base classes and common methods for data modeling persistence"""

import pydantic

from ._registry import RegistryTrackedMixin

CURRENT_FORMAT_VERSION = "0.0.0"


class BaseModel(pydantic.BaseModel):
    model_config = pydantic.ConfigDict(
        extra="forbid",
        ser_json_bytes="base64",
    )


class RegistryTrackedModel(RegistryTrackedMixin, BaseModel):
    pass
