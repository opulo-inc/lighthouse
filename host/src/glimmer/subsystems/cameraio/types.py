# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

import pydantic

from glimmer.common.result import Result


class CameraState(pydantic.BaseModel):
    name: str
    connected: bool = False
    error: str | None = None
    snapshot_url: str | None = None
    stream_url: str | None = None


class BaseCameraConfig(pydantic.BaseModel):
    name: str


class CameraError(Exception):
    """Base class for all camera-related errors"""


class SnapshotError(CameraError):
    """Error occurred during snapshot()"""


class ICamera(Protocol):
    async def start(self) -> CameraState: ...
    async def stop(self) -> CameraState: ...
    async def snapshot(self) -> Result[bytes, CameraError]: ...
