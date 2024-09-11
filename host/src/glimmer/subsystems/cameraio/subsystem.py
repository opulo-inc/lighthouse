# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from time import time_ns
from typing import Annotated, Any

import pydantic

from glimmer.common import logging
from glimmer.common.fura.asyncio import IAsyncIOServiceContext
from glimmer.common.math._internal import D
from glimmer.common.result import Err, Ok, Result, is_err, is_ok
from glimmer.simulator import canvas2d
from glimmer.subsystems import settings
from glimmer.subsystems.settings.subsystem import UseSectionSetter, async_use_settings_section

from ._http_camera import HTTPCamera, HTTPCameraConfig
from ._internal_feed import InternalFeed, InternalFeedConfig
from .types import CameraError, CameraState, ICamera, NullCamera, SnapshotError

log = logging.bind(prefix="cameraio")


class CameraIOState(pydantic.BaseModel):
    top: CameraState = CameraState()
    bottom: CameraState = CameraState()
    vision: CameraState = CameraState()


_CameraConfig = Annotated[InternalFeedConfig | HTTPCameraConfig, pydantic.Field(discriminator="driver")]
_camera_config_adapter = pydantic.TypeAdapter(_CameraConfig)


class _CameraManager:
    def __init__(self, *, name: str, state_changed_callback):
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


class _CameraIOSubsystem:
    def __init__(self, context: IAsyncIOServiceContext, save_settings: UseSectionSetter):
        super().__init__()
        self.context = context
        self.save_settings = save_settings
        self.state = CameraIOState()

        self.vision_feed = _CameraManager(name="vision", state_changed_callback=self._handle_camera_state_changed)
        self.top_camera = _CameraManager(name="top", state_changed_callback=self._handle_camera_state_changed)
        self.bottom_camera = _CameraManager(name="bottom", state_changed_callback=self._handle_camera_state_changed)

    def update_state(self):
        if self.top_camera:
            self.state.top = self.top_camera.state
        if self.bottom_camera:
            self.state.bottom = self.bottom_camera.state
        if self.vision_feed:
            self.state.vision = self.vision_feed.state

        self.context.fire_event("cameraio.on_state_changed", self.state)

    def _handle_camera_state_changed(self, *_):
        self.update_state()

    async def handle_settings_changed(self, section: dict[str, Any]):
        # TODO: Check for errors? Should we just populate the state's error field?
        vision_feed_settings = section.get("vision", dict(driver="internal", port=9010))
        _ = await self.vision_feed.handle_settings_changed(vision_feed_settings)

        # TODO: Default config for top camera?
        top_camera_settings = section.get("top", {})
        _ = await self.top_camera.handle_settings_changed(top_camera_settings)

        log.info("cameraio settings loaded", state=self.state)

    async def run(self):
        while True:
            await asyncio.sleep(1)

            if not isinstance(self.vision_feed.camera, InternalFeed):
                continue

            canvas = canvas2d.Canvas(640, 480)
            ctx = canvas.get_context()
            ctx.fill_style = (0, 1, 1, 1)
            ctx.fill_rect(0, 0, 640, 480)
            ctx.fill_style = (0, 0, 0, 1)
            ctx.fill_text(f"time: {time_ns()}", 100, 240)
            jpeg = canvas.as_jpeg()
            await self.vision_feed.camera.send_frame(bytes(jpeg))

    async def start(self):
        # Note: cameras aren't started until after settings is loaded.
        pass

    async def stop(self):
        for manager in [self.vision_feed, self.top_camera, self.bottom_camera]:
            _ = await manager.stop()


def setup_subsystem(context: IAsyncIOServiceContext):
    listen_settings, save_settings = async_use_settings_section(context, "cameraio")
    subsystem = _CameraIOSubsystem(context, save_settings)

    context.async_run = subsystem.run
    context.async_start = subsystem.start
    context.async_stop = subsystem.stop

    listen_settings(subsystem.handle_settings_changed)

    # TODO: Handle settings
    # TODO: Handle camera controls (exposure/etc.)
    # TODO: Handle listing devices

    context.register_command("cameraio.get_state", lambda: subsystem.state)
