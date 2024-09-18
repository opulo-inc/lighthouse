# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Annotated, Any, Self

import pydantic

from glimmer.common.result import Err, Ok, Result

from .http_camera import HTTPCamera, HTTPCameraDeviceSettings
from .null_camera import NullCamera, NullCameraDeviceSettings
from .types import CameraControlsSettings
from .ustreamer_camera import UStreamerCamera, UStreamerCameraDeviceSettings
from .virtual_camera import VirtualCamera, VirtualCameraDeviceSettings

type CameraTypes = HTTPCamera | NullCamera | UStreamerCamera | VirtualCamera
type CameraDeviceSettingsTypes = (
    HTTPCameraDeviceSettings | NullCameraDeviceSettings | UStreamerCameraDeviceSettings | VirtualCameraDeviceSettings
)


class CameraSettings(pydantic.BaseModel):
    device: Annotated[
        CameraDeviceSettingsTypes,
        pydantic.Field(
            discriminator="driver",
        ),
    ] = pydantic.Field(default_factory=NullCameraDeviceSettings, discriminator="driver")

    controls: CameraControlsSettings = pydantic.Field(default_factory=CameraControlsSettings)

    @classmethod
    def load(cls, data: dict[str, Any]) -> Result[Self, pydantic.ValidationError]:
        try:
            settings = cls.model_validate(data)
            return Ok(settings)
        except pydantic.ValidationError as err:
            return Err(err)


def create_camera_from_settings(settings: CameraSettings, name: str) -> CameraTypes:
    match settings.device:
        case VirtualCameraDeviceSettings():
            return VirtualCamera(name, settings.device)
        case HTTPCameraDeviceSettings():
            return HTTPCamera(name, settings.device)
        case UStreamerCameraDeviceSettings():
            return UStreamerCamera(name, settings.device)
        case NullCameraDeviceSettings():
            return NullCamera()
