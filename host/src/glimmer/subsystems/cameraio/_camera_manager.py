# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from typing import Annotated, Any

import pydantic

from glimmer.common import logging
from glimmer.common.result import Err, Ok, Result, is_err, is_ok

from ._http_camera import HTTPCamera, HTTPCameraConfig
from ._internal_feed import InternalFeed, InternalFeedConfig
from .types import CameraError, NullCamera

log = logging.bind(prefix="cameraio")

_CameraConfig = Annotated[InternalFeedConfig | HTTPCameraConfig, pydantic.Field(discriminator="driver")]
_camera_config_adapter = pydantic.TypeAdapter(_CameraConfig)


class CameraManager:
    def __init__(self, *, name: str, state_changed_callback: Callable[[], None]):
        super().__init__()
        self.name: str = name
        self.camera: NullCamera | InternalFeed | HTTPCamera = NullCamera()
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

        result = self._create_config_from_settings(settings_dict)
        if is_err(result):
            return await self._handle_config_error(result)

        config = result.unwrap()

        should_create_camera = await self._maybe_stop(config)
        if not should_create_camera:
            return Ok()

        self.camera = self._create_camera_from_config(config)

        result = await self._start_new_camera()

        if is_ok(result):
            log.success(f"started {self.name}")
        else:
            log.error(f"failed to start {self.name}", error=result.unwrap_err())

        return result

    async def _handle_config_error(self, result: Err[pydantic.ValidationError]):
        # If the settings aren't valid, log the error, stop any existing camera, and put the error in the state.
        err = result.unwrap_err()
        log.error(f"error loading settings for {self.name}", error=err)

        await self._stop_without_result()

        self.camera = NullCamera()
        self.camera.state.error = str(err)
        self._state_changed_callback()
        return result

    def _create_config_from_settings(
        self, settings_dict: dict[str, Any]
    ) -> Result[_CameraConfig, pydantic.ValidationError]:
        try:
            config = _camera_config_adapter.validate_python(settings_dict)
            return Ok(config)
        except pydantic.ValidationError as err:
            return Err(err)

    def _create_camera_from_config(self, config: _CameraConfig):
        match config:
            case InternalFeedConfig():
                return InternalFeed(self.name, config)
            case HTTPCameraConfig():
                return HTTPCamera(self.name, config)

    async def _maybe_stop(self, new_config) -> bool:
        if isinstance(self.camera, NullCamera):
            return True

        if self.camera.config == new_config:
            log.debug("config hasn't changed, doing nothing")
            return False

        log.debug("config changed, stopping...")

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
