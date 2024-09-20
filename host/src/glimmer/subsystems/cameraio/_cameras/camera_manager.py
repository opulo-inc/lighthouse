# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Any

import pydantic

from glimmer.common import logging
from glimmer.common.aio.restartable import Restartable
from glimmer.common.events import Emitter, Event
from glimmer.common.result import Err, Ok, Result

from .camera_settings import CameraSettings, create_camera_from_settings
from .null_camera import NullCamera
from .types import CameraState, ICamera


class CameraManager:
    def __init__(self, name: str):
        super().__init__()
        self.name: str = name
        self.camera: ICamera = NullCamera()
        self.settings = CameraSettings()
        self._on_state_changed = Emitter[CameraState]()
        self.on_state_changed: Event[CameraState] = self._on_state_changed.event
        self._runner: Restartable
        self._log = logging.bind(prefix=f"cameraio:{name}:manager")

    # Public methods

    @property
    def state(self):
        return self.camera.state

    async def __call__(self):
        # Created here instead of constructor to bind to the proper event loop
        self._runner = Restartable(self._run)
        return await self._runner()

    def handle_settings_changed(self, settings_dict: dict[str, Any]) -> Result[bool, pydantic.ValidationError]:
        self._log.debug(f"loading settings for {self.name}", settings=settings_dict)

        # Load the settings and deal with validation errors.
        result = CameraSettings.load(settings_dict)
        if err := result.unwrap_err():
            self._log.error(f"error loading settings for {self.name}", error=err)
            self._runner.stop()
            self._reset_with_err(err)
            return Err(err)

        # Check if the device settings are different. If so, the Camera needs to be restarted.
        settings = result.unwrap()

        if self._runner.is_running() and self.camera.device_settings == settings.device:
            self._log.debug("device settings haven't changed, doing nothing")
            return Ok(value=False)

        self._log.debug("applying new device settings", settings=settings)

        self._runner.restart(settings)

        return Ok(value=True)

    # Internals

    async def _run(self, settings: CameraSettings):
        self.settings = settings
        self._log.debug("starting camera", device=self.settings.device)

        # Create camera from settings
        self.camera = create_camera_from_settings(self.settings, self.name)
        self.camera.on_state_changed(self._handle_camera_state_changed)

        try:
            result = await self.camera.run()
            self._log.error(msg="camera.run() returned", result=result)

        except BaseException as err:
            self._log.error(msg="exiting via", err=err)
            raise

        self._log.debug(msg="exiting via return")

    def _handle_camera_state_changed(self, state: CameraState):
        self._on_state_changed.fire(state)

    def _reset_with_err(self, err):
        self.camera = NullCamera()
        self.camera.state.error = str(err)
        self._handle_camera_state_changed(self.camera.state)
