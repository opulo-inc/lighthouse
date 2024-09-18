# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Literal, Protocol, override

import pydantic
from blinker import Signal

from glimmer.common.aio.tasks import sleep_forever
from glimmer.common.result import Err, Ok, Result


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


class BaseDeviceSettings(pydantic.BaseModel):
    pass


class CameraControlsSettings(pydantic.BaseModel):
    # See: https://linuxtv.org/downloads/v4l-dvb-apis/userspace-api/v4l/control.html
    auto_brightness: bool | None = None
    auto_white_balance: bool | None = None
    backlight_compensation: int | None = None
    brightness: int | None = None
    contrast: int | None = None
    exposure_dynamtic_framerate: bool | None = None
    exposure_time_absolute: int | None = None
    gain: int | None = None
    gamma: int | None = None
    hue: int | None = None
    power_line_frequency: Literal[False] | Literal[50] | Literal[60] | None = None
    saturation: int | None = None
    sharpness: int | None = None
    white_balance_temperature: int | None = None

    other: dict[str, int | bool] = pydantic.Field(default_factory=dict)


class CameraError(Exception):
    """Base class for all camera-related errors"""


class SnapshotError(CameraError):
    """Error occurred during snapshot()"""


class ICamera(Protocol):
    state: CameraState
    on_state_changed: Signal

    async def run(self) -> Result[None, CameraError]: ...
    async def snapshot(self) -> Result[bytes, CameraError]: ...


class BaseCamera(ICamera):
    def __init__(self):
        super().__init__()
        self.state = CameraState()
        self.on_state_changed = Signal()

    def reset_state(self):
        self.state.reset()
        _ = self.on_state_changed.send()

    def update_state(self, **kwargs):
        self.state = self.state.model_copy(update=kwargs)
        _ = self.on_state_changed.send()


class NullCameraDeviceSettings(BaseDeviceSettings):
    driver: Literal["null"] = "null"


class NullCamera(BaseCamera):
    device_settings: NullCameraDeviceSettings

    def __init__(self):
        super().__init__()
        self.device_settings = NullCameraDeviceSettings()

    @override
    async def run(self) -> Result[None, CameraError]:
        await sleep_forever()
        return Ok()

    @override
    async def snapshot(self) -> Result[bytes, CameraError]:
        return Err(CameraError("not configured"))
