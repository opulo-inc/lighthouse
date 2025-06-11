# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Literal, Protocol, Self

import pydantic

from glimmer.common.canvas2d import IImageBitmap, ImageTransforms
from glimmer.common.events import Event
from glimmer.common.geometry import Vec2
from glimmer.common.pydantic_ext import ExceptionAsStr, model_replace

from . import v4l2

CameraControlValues = v4l2.ControlValues
CameraControlInfo = v4l2.ControlInfo
CameraControls = v4l2.Controls


class ICamera(Protocol):
    name: str
    on_state_changed: Event[CameraState]

    def state(self) -> CameraState: ...
    def supports_streaming(self) -> bool: ...
    def supports_controls(self) -> bool: ...
    def is_streaming(self) -> bool: ...
    def start_streaming(self) -> None: ...
    def stop_streaming(self) -> None: ...
    def list_controls(self) -> CameraControls: ...
    def set_controls(self, values: CameraControlValues, *, force_all: bool = False) -> CameraControls: ...
    def set_transforms(self, transforms: CameraTransforms) -> None: ...
    def take_snapshot(self) -> IImageBitmap: ...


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
    scale: Vec2 = Vec2(1, 1)
    translate: Vec2 = Vec2(0, 0)

    # Note: this would be annotated as Literal[0, 90, 180, 270], but Pydantic doesn't try to coerce strings to numbers
    # for Literal fields, so we just accept any number here.
    rotate: float = 0

    @pydantic.computed_field
    @property
    def matrix(self) -> list[float]:
        return list(self.to_image_transforms().matrix3().to_affine())

    @pydantic.computed_field
    @property
    def is_default(self) -> bool:
        return (
            self.flip_vertical is False
            and self.flip_horizontal is False
            and self.scale == Vec2(1, 1)
            and self.rotate == 0
            and self.translate == Vec2(0, 0)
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


class CameraConfig(pydantic.BaseModel):
    """Camera configuration is the low-level options that determine how to talk to the camera."""

    # Note: these used to be separate models for each type of camera driver, but it made serialization more complicated
    # with little gain, so they're all just together here.
    type: Literal["null", "external", "virtual", "ustreamer"] = "null"

    # HTTP/external settings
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
    def validate_type(self):
        match self.type:
            case "null":
                pass
            case "external":
                assert self.url is not None, "http camera must have a url"
            case "virtual":
                assert self.port is not None, "virtual cameras must have a port"
            case "ustreamer":
                assert self.device is not None, "ustreamer cameras must have a device"
                assert self.port is not None, "ustreamer camera must have a port"

        return self

    @pydantic.computed_field()
    @property
    def summary(self) -> str:
        match self.type:
            case "null":
                return "null://"
            case "external":
                return f"{self.url}"
            case "virtual":
                return f"virtual://:{self.port}"
            case "ustreamer":
                return f"ustreamer://{self.device}:{self.port}"


class CameraState(pydantic.BaseModel):
    config: CameraConfig = pydantic.Field(default_factory=CameraConfig)
    transforms: CameraTransforms = pydantic.Field(default_factory=CameraTransforms)

    supports_controls: bool = False
    controls: CameraControls | None = None

    supports_streaming: bool = False
    is_streaming: bool = False
    stream_url: str | None = None
    stream_error: ExceptionAsStr | None = None


class CameraSettings(pydantic.BaseModel):
    """Camera settings encompass the camera's low-level configuration, image transformations, and controls
    (exposure, contrast, etc.)"""

    config: CameraConfig = pydantic.Field(default_factory=CameraConfig)
    transforms: CameraTransforms = pydantic.Field(default_factory=CameraTransforms)
    controls: CameraControlValues = pydantic.Field(default_factory=CameraControlValues)

    @classmethod
    def from_camera_state(cls, state: CameraState) -> Self:
        kw = {}
        if state.supports_controls and state.controls is not None:
            kw = dict(controls=CameraControlValues.from_controls(state.controls))

        return cls(config=state.config.model_copy(), transforms=state.transforms.model_copy(), **kw)

    def replace_from_camera_state(self, state: CameraState) -> Self:
        updated = self.from_camera_state(state)
        return model_replace(self, updated)


class ICameraStreamer(Protocol):
    """A streamer is responsible for starting and stopping video capture and streaming over HTTP."""

    on_stream_stopped: Event[Exception | None]

    def is_streaming(self) -> bool: ...
    def stream_url(self) -> str: ...
    def start(self) -> None: ...
    def stop(self) -> None: ...
    def error(self) -> Exception | None: ...


class ICameraSnapshotter(Protocol):
    """A snapshotter is responsible for grabbing a single frame from the camera and returning it as jpeg bytes."""

    def take_snapshot(self) -> bytes: ...


class ICameraController(Protocol):
    """A controller is responsible for reading and modifying camera controls (exposure, contrast, etc.)"""

    def list_controls(self) -> CameraControls: ...
    def set_controls(self, values: CameraControlValues) -> CameraControls: ...
