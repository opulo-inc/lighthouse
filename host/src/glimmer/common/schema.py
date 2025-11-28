# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pydantic import BaseModel


class Schema(
    BaseModel,
    extra="allow",
    frozen=True,
):
    """Base model for "schema"s - explicitly typed data transfer objects"""

    pass
