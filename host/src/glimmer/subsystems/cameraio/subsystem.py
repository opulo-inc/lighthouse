# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from time import time_ns
from typing import Any

import pydantic

from glimmer.common import logging
from glimmer.common.aio.tasks import cancel_and_wait
from glimmer.common.fura.asyncio import IAsyncIOServiceContext
from glimmer.simulator import canvas2d
from glimmer.subsystems.settings.subsystem import UseSectionSetter, async_use_settings_section

from ._camera_manager import CameraManager
from ._virtual_camera import VirtualCamera
from .types import CameraState

log = logging.bind(prefix="cameraio")


class CameraIOState(pydantic.BaseModel):
    top: CameraState = CameraState()
    bottom: CameraState = CameraState()
    vision: CameraState = CameraState()


class _CameraIOSubsystem:
    def __init__(self, context: IAsyncIOServiceContext, save_settings: UseSectionSetter):
        super().__init__()
        self.context = context
        self.save_settings = save_settings
        self.state = CameraIOState()

        self.vision_feed = CameraManager(name="vision")
        self.top_camera = CameraManager(name="top")
        self.bottom_camera = CameraManager(name="bottom")

        for cam in [self.vision_feed, self.top_camera, self.bottom_camera]:
            _ = cam.on_state_changed.connect(self._handle_camera_state_changed)

        self.tasks = set[asyncio.Task]()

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
        log.success("camera state changed", state=self.state)

    async def handle_settings_changed(self, section: dict[str, Any]):
        # Note: Errors aren't handled here, rather, they're stored in self.state.
        vision_feed_settings = section.get("vision", dict(device=dict(driver="virtual", port=9010)))
        _ = self.vision_feed.handle_settings_changed(vision_feed_settings)

        # TODO: Default settings for top/bottom camera?
        top_camera_settings = section.get("top")
        if top_camera_settings is not None:
            _ = self.top_camera.handle_settings_changed(top_camera_settings)

        bottom_camera_settings = section.get("bottom")
        if bottom_camera_settings is not None:
            _ = self.top_camera.handle_settings_changed(bottom_camera_settings)

        log.info("cameraio settings loaded", state=self.state)

    async def run(self):
        # TODO: This is debug code to help with testing out this subsystem

        last_state = self.state

        while True:
            await asyncio.sleep(1)

            if last_state != self.state:
                last_state = self.state
                log.info("cameraio state", state=last_state)

            if not isinstance(self.vision_feed.camera, VirtualCamera):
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
        # Note: cameras aren't actually connected until after settings is loaded.

        for cam in [self.vision_feed, self.top_camera, self.bottom_camera]:
            self.tasks.add(asyncio.create_task(cam.run()))

    async def stop(self):
        await cancel_and_wait(*self.tasks)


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
