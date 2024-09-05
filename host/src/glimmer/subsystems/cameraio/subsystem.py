# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from collections.abc import ByteString
from typing import Literal

import aiohttp
import pydantic
from aiohttp import web

from glimmer.common import logging
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.fura.asyncio import IAsyncIOServiceContext
from glimmer.common.result import Err, Ok, Result
from glimmer.common.web.mjpeg import MJPEGStreamManager
from glimmer.common.web.runner import WebAppRunner

log = logging.bind(prefix="cameraio")


class CameraState(pydantic.BaseModel):
    name: str
    connected: bool = False
    error: str | None = None
    snapshot_url: str | None = None
    stream_url: str | None = None


class CameraConfig(pydantic.BaseModel):
    name: str
    driver: Literal["ustreamer"] | Literal["stub"] | Literal["external"] | None = None
    device: str | None = None
    port: int | None = None


class CameraError(Exception):
    pass


class SnapshotError(CameraError):
    pass


class _ExternalCamera:
    def __init__(self, config: CameraConfig):
        super().__init__()
        self.config = config
        self.state = CameraState(name=self.config.name)
        self._session = None

    @property
    def base_url(self) -> str:
        assert self.config.device is not None
        return self.config.device

    async def start(self) -> CameraState:
        cfg = self.config
        self.state.connected = False
        self.state.error = None

        if not cfg.device:
            self.state.error = "No URL specified in config.device"
            return self.state

        self._session = aiohttp.ClientSession()

        self.state.snapshot_url = f"{self.base_url}/snapshot"
        self.state.stream_url = f"{self.base_url}/stream"
        self.state.connected = True

        return self.state

    async def stop(self) -> CameraState:
        if self._session is not None:
            await self._session.close()
            self._session = None

        self.state = CameraState(name=self.config.name, connected=False)
        return self.state

    async def snapshot(self) -> Result[bytes, SnapshotError]:
        if self._session is None or not self.state.snapshot_url:
            return Err(SnapshotError("not connected"))

        async with self._session.get(self.state.snapshot_url) as resp:
            if resp.status != 200:
                return Err(SnapshotError(f"request failed, status code {resp.status}"))

            return Ok(await resp.read())


class _InternalCamera:
    def __init__(self, config: CameraConfig):
        super().__init__()
        self.config = config
        self.state = CameraState(name=self.config.name)
        self._thread = None
        self._manager = None

    async def start(self) -> CameraState:
        cfg = self.config
        self.state.connected = False
        self.state.error = None

        if not cfg.port:
            self.state.error = "No port specified in config"
            return self.state

        log = logging.bind(prefix=f"cameraio:{cfg.name}")
        self._manager = MJPEGStreamManager(log=log)
        app = web.Application()
        _ = app.add_routes(self._manager.routes())
        runner = WebAppRunner(app, log=log, port=cfg.port)
        self._thread = RunnerThread(runner, name=f"cameraio:{cfg.name}")
        self._thread.start()

        return self.state

    async def stop(self) -> CameraState:
        if self._thread:
            self._thread.stop()
            self._thread = None
            self._manager = None

        self.state = CameraState(name=self.config.name, connected=False)
        return self.state

    async def snapshot(self) -> Result[bytes, SnapshotError]:
        if self._manager is None:
            return Err(SnapshotError("not started"))

        return Ok(bytes(self._manager.frame))

    async def send_frame(self, name: str, frame: ByteString):
        if self._thread is None or self._manager is None:
            return

        self._thread.run_in_loop(self._manager.send_frame(frame))


class CameraIOState(pydantic.BaseModel):
    top: CameraState = CameraState(name="top")
    bottom: CameraState = CameraState(name="bottom")
    vision: CameraState = CameraState(name="vision")


class _CameraIOSubsystem:
    def __init__(self):
        super().__init__()
        self.state = CameraIOState()
        self.top_camera = _ExternalCamera(
            config=CameraConfig(
                name="top",
                driver="external",
                device="http://localhost:9010",
            )
        )
        self.vision_feed = _InternalCamera(config=CameraConfig(name="vision", driver="external", port=9010))

    async def run(self):
        while True:
            await asyncio.sleep(1)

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

    context.register_command("cameraio.get_state", lambda: subsystem.state)
