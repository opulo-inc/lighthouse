# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Mapping, Sequence
from typing import Any

type JSONArray = Sequence[Any]
type JSONObject = Mapping[str, Any]

# NOTE: JSON-RPC's spec calls these "Parameter Values" which is what we'd typically just call "Arguments". Therefore,
# even though the field is named "params", the type is "ParameterValues".

type ParameterValues = JSONArray | JSONObject | None
type Result = JSONArray | JSONObject | Any | None
type ErrorData = JSONArray | JSONObject | Any | None
type RequestID = int | str | None


class ErrorCode(enum.IntEnum):
    PARSE_ERROR = -32700
    """Could not parse request"""

    INVALID_REQUEST = -32600
    """Request parsed, but invalid format."""

    METHOD_NOT_FOUND = -32601
    """Request parsed & validated, but method not found"""

    INVALID_PARAMS = -32602
    """Request parsed & validated, method found, but invalid parameters"""

    INTERNAL_ERROR = -32603
    """Oh no"""
