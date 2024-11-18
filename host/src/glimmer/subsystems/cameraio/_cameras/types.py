# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Literal, Protocol, Self

import pydantic

from glimmer.common.events import Event
from glimmer.common.result import Result
from glimmer.subsystems.cameraio import _v4l2

ControlValues = _v4l2.ControlValues
ControlInfo = _v4l2.ControlInfo
Controls = _v4l2.Controls


class ICamera(Protocol):
    name: str
    state: CameraState
    on_state_changed: Event[CameraState]
    settings: CameraSettings

    async def run(self) -> Result[None, CameraError]: ...
    async def snapshot(self) -> Result[bytes, CameraError]: ...
    async def read_controls(self) -> Result[Controls, CameraError]: ...
    async def write_controls(self, values: ControlValues) -> Result[Controls, CameraError]: ...


class CameraSettings(pydantic.BaseModel):
    # Note: these used to be separate models for each type of camera, but it made serialization more complicated with
    # little gain.

    driver: Literal["null", "http", "virtual", "ustreamer"] = "null"

    # HTTP settings
    url: str | None = None

    # Ustreamer/virtual settings
    device: str | None = None
    port: int | None = None

    resolution: str = "1280x720"
    format: str = "MJPEG"
    desired_fps: int = 15
    min_frame_size: int = 256
    persistent: bool = True
    quality: int = 80
    device_timeout: int = 10
    device_error_delay: int = 1
    verbose: bool = False

    # HACK: although ustreamer has command-line flags for these settings, basically no cameras support them.
    # therefore, this doesn't have an effect on the hardware side of things. Our present strategy is to have the client
    # apply transformations to the preview image as needed. UstreamerCamera's snapshot() also does the rotation
    # before handing off the image.
    flip_vertical: bool = False
    flip_horizontal: bool = False
    rotation: Literal[0, 90, 180, 270] = 0

    controls: ControlValues = pydantic.Field(default_factory=ControlValues)

    @pydantic.model_validator(mode="after")
    def validate_driver(self):
        match self.driver:
            case "null":
                pass
            case "http":
                assert self.url is not None
            case "virtual":
                assert self.port is not None
            case "ustreamer":
                assert self.device is not None
                assert self.port is not None

        return self

    def summary(self):
        match self.driver:
            case "null":
                return "Null()"
            case "http":
                return f"HTTP(url={self.url})"
            case "virtual":
                return f"Virtual(port={self.port})"
            case "ustreamer":
                return f"Ustreamer(device={self.device}, port={self.port})"

    def compare(self, other: Self) -> set[str]:
        changed = set()
        model_fields = type(self).model_fields.keys()
        for field in model_fields:
            if getattr(self, field) != getattr(other, field):
                changed.add(field)

        return changed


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


class CameraManagerState(pydantic.BaseModel):
    camera: CameraState = pydantic.Field(default_factory=CameraState)
    settings: CameraSettings = pydantic.Field(default_factory=CameraSettings)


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
    """Error occurred while reading or writing controls"""


class ControlsNotSupportedError(ControlError):
    """The camera doesn't support controls"""
