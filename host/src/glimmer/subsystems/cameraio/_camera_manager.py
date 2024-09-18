# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Annotated, Any, Self

import blinker
import pydantic

from glimmer.common import logging
from glimmer.common.aio.restartable_task import RestartableTask
from glimmer.common.result import Err, Ok, Result, is_err

from ._http_camera import HTTPCamera, HTTPCameraDeviceSettings
from ._ustreamer_camera import UStreamerCamera, UStreamerCameraDeviceSettings
from ._virtual_camera import VirtualCamera, VirtualCameraDeviceSettings
from .types import CameraControlsSettings, NullCamera, NullCameraDeviceSettings

log = logging.bind(prefix="cameraio")


class CameraSettings(pydantic.BaseModel):
    device: Annotated[
        VirtualCameraDeviceSettings
        | HTTPCameraDeviceSettings
        | UStreamerCameraDeviceSettings
        | NullCameraDeviceSettings,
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

    def create_camera(self, name: str):
        match self.device:
            case VirtualCameraDeviceSettings():
                return VirtualCamera(name, self.device)
            case HTTPCameraDeviceSettings():
                return HTTPCamera(name, self.device)
            case UStreamerCameraDeviceSettings():
                return UStreamerCamera(name, self.device)
            case NullCameraDeviceSettings():
                return NullCamera()


class CameraManager:
    def __init__(self, name: str):
        super().__init__()
        self.name: str = name
        self.camera: NullCamera | VirtualCamera | HTTPCamera | UStreamerCamera = NullCamera()
        self.settings = CameraSettings()
        self.on_state_changed = blinker.Signal()
        self._runner: RestartableTask
        self._log = log.bind(prefix=f"cameraio:{name}:manager")

    @property
    def state(self):
        return self.camera.state

    def _handle_camera_state_change(self, *args, **kwargs):
        _ = self.on_state_changed.send()

    async def run(self):
        # Created here instead of constructor to bind to the proper event loop
        self._runner = RestartableTask(self._run)
        return await self._runner

    async def _run(self, *args, **kwargs):
        self._log.warning("started", device=self.settings.device)

        # Create camera from settings
        self.camera = self.settings.create_camera(self.name)
        _ = self.camera.on_state_changed.connect(self._handle_camera_state_change)

        try:
            result = await self.camera.run()
            self._log.warning(msg="camera.run() returned", result=result)

        except BaseException as err:
            self._log.warning(msg="ended via", err=err)
            raise

        finally:
            self._log.warning(msg="exiting")

    def handle_settings_changed(self, settings_dict: dict[str, Any]) -> Result[None, pydantic.ValidationError]:
        self._log.debug(f"loading settings for {self.name}", settings=settings_dict)

        result = CameraSettings.load(settings_dict)
        if is_err(result):
            return self._handle_settings_error(result)

        settings = result.unwrap()

        if self._runner.is_running() and self.camera.device_settings == settings.device:
            self._log.debug("device settings haven't changed, doing nothing")
            return Ok()

        self._log.debug("applying new device settings", settings_dict=settings_dict, settings=settings)
        self.settings = settings
        self._runner.restart(settings=settings)

        return Ok()

    def _handle_settings_error(self, result: Err[pydantic.ValidationError]):
        # If the settings aren't valid, log the error, stop any existing camera, and put the error in the state.
        err = result.unwrap_err()
        self._log.error(f"error loading settings for {self.name}", error=err)

        _ = self._runner.cancel()
        self.camera = NullCamera()
        self.camera.state.error = str(err)
        self._handle_camera_state_change()
        return result
