# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Literal, Protocol

import pydantic

from glimmer.common.canvas2d.helpers import ImageTransforms
from glimmer.common.events import Event
from glimmer.common.math import Vec2D

from . import v4l2

CameraControlValues = v4l2.ControlValues
CameraControlInfo = v4l2.ControlInfo
CameraControls = v4l2.Controls


class ICamera(Protocol):
    name: str
    on_state_changed: Event[CameraState]
    settings: CameraSettings

    def state(self) -> CameraState: ...
    async def run(self) -> None: ...
    async def snapshot(self) -> bytes: ...
    async def get_controls(self) -> CameraControls: ...
    async def set_controls(self, values: CameraControlValues) -> CameraControls: ...
    async def set_transforms(self, transforms: CameraTransforms): ...


class CameraTransforms(pydantic.BaseModel):
    """A set of transformations applied to frames/snapshots from a given camera.

    This is handled via `canvas2d.ImageTransforms`, which applies the transformations in the order flip, scale, rotate,
    then translate.

    Note that although some cameras have hardware support for these kinds of transformations, it isn't widely supported
    or even supported on the cameras chosen for the Lumen. Our solution is to do these transformations in software
    after capture, however, transforming every frame would be far too taxing on the host.

    Therefore these transformations are not applied to the camera stream, only to `ICamera.get_snapshot()`. To
    account for this, this information is used by the client to apply the transformations to the stream preview via
    CSS. This vastly reduces the CPU load on the host.
    """

    flip_vertical: bool = False
    flip_horizontal: bool = False
    scale: Vec2D = Vec2D(1, 1)
    translate: Vec2D = Vec2D(0, 0)

    # Note: this would be annotated as Literal[0, 90, 180, 270], but Pydantic doesn't try to coerce strings to numbers
    # for Literal fields, so we just accept any number here.
    rotate: float = 0

    @pydantic.computed_field
    @property
    def matrix(self) -> list[float]:
        return self.to_image_transforms().matrix3().to_column_major()

    @pydantic.computed_field
    @property
    def is_default(self) -> bool:
        return (
            self.flip_vertical is False
            and self.flip_horizontal is False
            and self.scale == Vec2D(1, 1)
            and self.rotate == 0
            and self.translate == Vec2D(0, 0)
        )

    def to_image_transforms(self):
        return ImageTransforms(
            flip_vertical=self.flip_vertical,
            flip_horizontal=self.flip_horizontal,
            scale_x=self.scale.x,
            scale_y=self.scale.y,
            rotate=self.rotate,
            translate_x=self.translate.x,
            translate_y=self.translate.y,
        )


class CameraDriverConfig(pydantic.BaseModel):
    # Note: these used to be separate models for each type of camera driver, but it made serialization more complicated
    # with little gain, so they're all just together here.
    driver: Literal["null", "http", "virtual", "ustreamer"] = "null"

    # HTTP settings
    url: str | None = None

    # Ustreamer/virtual settings
    device: str | None = None
    port: int | None = None

    # Ustreamer settings
    resolution: str = "1280x720"
    format: str = "MJPEG"
    desired_fps: int = 15
    min_frame_size: int = 256
    persistent: bool = True
    quality: int = 80
    device_timeout: int = 10
    device_error_delay: int = 1
    verbose: bool = False

    @pydantic.model_validator(mode="after")
    def validate_driver(self):
        match self.driver:
            case "null":
                pass
            case "http":
                assert self.url is not None, "http camera must have a url"
            case "virtual":
                assert self.port is not None, "virtual cameras must have a port"
            case "ustreamer":
                assert self.device is not None, "ustreamer cameras must have a device"
                assert self.port is not None, "ustreamer camera must have a port"

        return self

    def summary(self):
        match self.driver:
            case "null":
                return "null://"
            case "http":
                return f"{self.url}"
            case "virtual":
                return f"virtual://:{self.port}"
            case "ustreamer":
                return f"ustreamer://{self.device}:{self.port}"


class CameraSettings(pydantic.BaseModel):
    driver: CameraDriverConfig = pydantic.Field(default_factory=CameraDriverConfig)
    transforms: CameraTransforms = pydantic.Field(default_factory=CameraTransforms)
    controls: CameraControlValues = pydantic.Field(default_factory=CameraControlValues)


class CameraState(pydantic.BaseModel):
    device: str | None = None
    connected: bool = False
    error: str | None = None
    snapshot_url: str | None = None
    stream_url: str | None = None
    controls: CameraControls | None = None
    transforms: CameraTransforms = pydantic.Field(default_factory=CameraTransforms)


class CameraManagerState(pydantic.BaseModel):
    camera: CameraState = pydantic.Field(default_factory=CameraState)
    settings: CameraSettings = pydantic.Field(default_factory=CameraSettings)
