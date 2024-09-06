# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from time import time, time_ns

import pydantic

from glimmer.common import logging
from glimmer.common.fura.asyncio import IAsyncIOServiceContext
from glimmer.simulator import canvas2d

from ._http_camera import HTTPCamera, HTTPCameraConfig
from ._internal_feed import InternalFeed, InternalFeedConfig
from .types import CameraState

log = logging.bind(prefix="cameraio")


class CameraIOState(pydantic.BaseModel):
    top: CameraState = CameraState(name="top")
    bottom: CameraState = CameraState(name="bottom")
    vision: CameraState = CameraState(name="vision")


class _CameraIOSubsystem:
    # TODO: Handle state updates & propagation

    def __init__(self):
        super().__init__()
        self.state = CameraIOState()
        self.top_camera = HTTPCamera(
            config=HTTPCameraConfig(
                name="top",
                url="http://localhost:9010",
            )
        )
        self.vision_feed = InternalFeed(
            config=InternalFeedConfig(
                name="vision",
                port=9010,
            )
        )

    async def run(self):
        while True:
            await asyncio.sleep(1)

            canvas = canvas2d.Canvas(640, 480)
            ctx = canvas.get_context()
            ctx.fill_style = (0, 1, 1, 1)
            ctx.fill_rect(0, 0, 640, 480)
            ctx.fill_style = (0, 0, 0, 1)
            ctx.fill_text(f"time: {time_ns()}", 100, 240)
            jpeg = canvas.as_jpeg()
            await self.vision_feed.send_frame(bytes(jpeg))

    async def start(self):
        _ = await self.top_camera.start()
        _ = await self.vision_feed.start()

    async def stop(self):
        log.info("shutting down cameraio")
        _ = await self.top_camera.stop()
        _ = await self.vision_feed.stop()


def setup_subsystem(context: IAsyncIOServiceContext):
    subsystem = _CameraIOSubsystem()

    context.async_run = subsystem.run
    context.async_start = subsystem.start
    context.async_stop = subsystem.stop

    # TODO: Handle settings
    # TODO: Handle camera controls (exposure/etc.)
    # TODO: Handle listing devices

    context.register_command("cameraio.get_state", lambda: subsystem.state)
