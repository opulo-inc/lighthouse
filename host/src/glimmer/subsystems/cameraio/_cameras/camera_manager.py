# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Any

import pydantic

from glimmer.common import logging
from glimmer.common.aio.restartable_task import RestartableTask
from glimmer.common.events import Emitter, Event
from glimmer.common.result import Err, Ok, Result, is_err

from .camera_settings import CameraSettings, create_camera_from_settings
from .null_camera import NullCamera
from .types import CameraState, ICamera

log = logging.bind(prefix="cameraio")


class CameraManager:
    def __init__(self, name: str):
        super().__init__()
        self.name: str = name
        self.camera: ICamera = NullCamera()
        self.settings = CameraSettings()
        self._on_state_changed = Emitter[CameraState]()
        self.on_state_changed: Event[CameraState] = self._on_state_changed.event
        self._runner: RestartableTask
        self._log = log.bind(prefix=f"cameraio:{name}:manager")

    @property
    def state(self):
        return self.camera.state

    def _handle_camera_state_changed(self, state: CameraState):
        self._on_state_changed.fire(state)

    async def run(self):
        # Created here instead of constructor to bind to the proper event loop
        self._runner = RestartableTask(self._run)
        return await self._runner

    async def _run(self, *args, **kwargs):
        self._log.debug("starting", device=self.settings.device)

        # Create camera from settings
        self.camera = create_camera_from_settings(self.settings, self.name)
        self.camera.on_state_changed(self._handle_camera_state_changed)

        try:
            result = await self.camera.run()
            self._log.error(msg="camera.run() returned", result=result)

        except BaseException as err:
            self._log.error(msg="ended via", err=err)
            raise

        finally:
            self._log.debug(msg="exiting")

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
        self._handle_camera_state_changed(self.camera.state)
        return result
