# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Any, Self

import pydantic

from glimmer.common import logging
from glimmer.common.result import Err, Ok, Result, is_err, is_ok

from ._http_camera import HTTPCamera, HTTPCameraDeviceSettings
from ._ustreamer_camera import UStreamerCamera, UStreamerCameraDeviceSettings
from ._virtual_camera import VirtualCamera, VirtualCameraDeviceSettings
from .types import CameraControlsSettings, CameraError, NullCamera

log = logging.bind(prefix="cameraio")


class CameraSettings(pydantic.BaseModel):
    device: Annotated[
        VirtualCameraDeviceSettings | HTTPCameraDeviceSettings | UStreamerCameraDeviceSettings,
        pydantic.Field(discriminator="driver"),
    ]
    controls: CameraControlsSettings = pydantic.Field(default_factory=CameraControlsSettings)

    @classmethod
    def load(cls, data: dict[str, Any]) -> Result[Self, pydantic.ValidationError]:
        try:
            settings = cls.model_validate(data)
            return Ok(settings)
        except pydantic.ValidationError as err:
            return Err(err)

    def create_camera(self, name: str):
        match self.device:
            case VirtualCameraDeviceSettings():
                return VirtualCamera(name, self.device)
            case HTTPCameraDeviceSettings():
                return HTTPCamera(name, self.device)
            case UStreamerCameraDeviceSettings():
                return UStreamerCamera(name, self.device)


class CameraManager:
    def __init__(self, *, name: str, state_changed_callback: Callable[[], None]):
        super().__init__()
        self.name: str = name
        self.camera: NullCamera | VirtualCamera | HTTPCamera | UStreamerCamera = NullCamera()
        self.settings = CameraControlsSettings()
        self._state_changed_callback = state_changed_callback

    @property
    def state(self):
        return self.camera.state

    async def stop(self) -> Result[None, CameraError]:
        return await self.camera.stop()

    async def handle_settings_changed(
        self, settings_dict: dict[str, Any]
    ) -> Result[None, CameraError | pydantic.ValidationError]:
        log.info(f"loading settings for {self.name}", settings=settings_dict)

        result = CameraSettings.load(settings_dict)
        if is_err(result):
            return await self._handle_settings_error(result)

        settings = result.unwrap()

        should_create_camera = await self._maybe_stop(settings)
        if not should_create_camera:
            return Ok()

        self.camera = settings.create_camera(self.name)

        result = await self._start_new_camera()

        if is_ok(result):
            log.success(f"started {self.name}")
        else:
            log.error(f"failed to start {self.name}", error=result.unwrap_err())

        return result

    async def _handle_settings_error(self, result: Err[pydantic.ValidationError]):
        # If the settings aren't valid, log the error, stop any existing camera, and put the error in the state.
        err = result.unwrap_err()
        log.error(f"error loading settings for {self.name}", error=err)

        await self._stop_without_result()

        self.camera = NullCamera()
        self.camera.state.error = str(err)
        self._state_changed_callback()
        return result

    async def _maybe_stop(self, new_setings: CameraSettings) -> bool:
        if isinstance(self.camera, NullCamera):
            return True

        if self.camera.device_settings == new_setings.device:
            log.debug("device settings haven't changed, doing nothing")
            return False

        log.debug("device settings changed, stopping...")

        await self._stop_without_result()

        return True

    async def _stop_without_result(self):
        result = await self.camera.stop()
        if is_err(result):
            log.warning("error while stopping camera", error=result.unwrap_err())

    async def _start_new_camera(self) -> Result[None, CameraError]:
        assert self.camera is not None

        _ = self.camera.on_state_changed.connect(self._state_changed_callback)
        return await self.camera.start()
