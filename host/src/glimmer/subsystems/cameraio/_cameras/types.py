# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Any, Literal, Protocol

import pydantic

from glimmer.common.events import Event
from glimmer.common.result import Result


class BaseDeviceSettings(pydantic.BaseModel):
    pass


class CameraControlsSettings(pydantic.BaseModel):
    # See: https://linuxtv.org/downloads/v4l-dvb-apis/userspace-api/v4l/control.html
    auto_brightness: bool | None = None
    auto_white_balance: bool | None = None
    auto_exposure: bool | None = None
    backlight_compensation: int | None = None
    brightness: int | None = None
    contrast: int | None = None
    exposure_dynamic_framerate: bool | None = None
    exposure_time_absolute: int | None = None
    gain: int | None = None
    gamma: int | None = None
    hue: int | None = None
    power_line_frequency: Literal[False] | Literal[50] | Literal[60] | None = None
    saturation: int | None = None
    sharpness: int | None = None
    white_balance_temperature: int | None = None

    other: dict[str, int | bool] = pydantic.Field(default_factory=dict)


class CameraState(pydantic.BaseModel):
    device: str | None = None
    connected: bool = False
    error: str | None = None
    snapshot_url: str | None = None
    stream_url: str | None = None

    def reset(self):
        self.connected = False
        self.error = None
        self.snapshot_url = None
        self.stream_url = None


class CameraError(Exception):
    """Base class for all camera-related errors"""


class SnapshotError(CameraError):
    """Error occurred during snapshot()"""


class ICamera(Protocol):
    state: CameraState
    on_state_changed: Event[CameraState]
    device_settings: Any

    async def run(self) -> Result[None, CameraError]: ...
    async def snapshot(self) -> Result[bytes, CameraError]: ...
