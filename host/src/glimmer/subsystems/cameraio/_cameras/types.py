# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Any, Protocol, Self

import pydantic

from glimmer.common.events import Event
from glimmer.common.result import Result
from glimmer.subsystems.cameraio import _v4l2

ControlValues = _v4l2.ControlValues
ControlInfo = _v4l2.ControlInfo
Controls = _v4l2.Controls


class BaseDeviceSettings(pydantic.BaseModel):
    pass


class CameraState(pydantic.BaseModel):
    device: str | None = None
    connected: bool = False
    error: str | None = None
    snapshot_url: str | None = None
    stream_url: str | None = None
    controls: Controls | None = None

    def reset(self):
        self.connected = False
        self.error = None
        self.snapshot_url = None
        self.stream_url = None
        self.controls = None


class CameraError(Exception):
    """Base class for all camera-related errors"""

    @classmethod
    def wrap(cls, msg: str, other: Exception) -> Self:
        err = cls(f"{msg}: {other}")
        err.__cause__ = other
        return err


class SnapshotError(CameraError):
    """Error occurred during snapshot()"""


class ControlError(CameraError):
    """Error occured while reading or writing controls"""


class ControlsNotSupportedError(ControlError):
    """The camera doesn't support controls"""


class ICamera(Protocol):
    state: CameraState
    on_state_changed: Event[CameraState]
    device_settings: Any

    async def run(self) -> Result[None, CameraError]: ...
    async def snapshot(self) -> Result[bytes, CameraError]: ...
    async def read_controls(self) -> Result[Controls, CameraError]: ...
    async def write_controls(self, values: ControlValues) -> Result[Controls, CameraError]: ...
