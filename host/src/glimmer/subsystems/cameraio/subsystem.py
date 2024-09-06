# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from collections.abc import ByteString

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


class BaseCameraConfig(pydantic.BaseModel):
    name: str


class CameraError(Exception):
    pass


class SnapshotError(CameraError):
    pass


class HTTPCameraConfig(BaseCameraConfig):
    url: str


class HTTPCamera:
    def __init__(self, config: HTTPCameraConfig):
        super().__init__()
        self.config = config
        self.state = CameraState(name=self.config.name)
        self._session = None

    async def start(self) -> CameraState:
        self.state.connected = False
        self.state.error = None

        self._session = aiohttp.ClientSession()

        self.state.snapshot_url = f"{self.config.url}/snapshot"
        self.state.stream_url = f"{self.config.url}/stream"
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


class InternalFeedConfig(BaseCameraConfig):
    port: int


class InternalFeed:
    def __init__(self, config: InternalFeedConfig):
        super().__init__()
        self.config = config
        self.state = CameraState(name=self.config.name)
        self._thread = None
        self._manager = None

    async def start(self) -> CameraState:
        self.state.connected = False
        self.state.error = None

        log = logging.bind(prefix=f"cameraio:{self.config.name}")
        self._manager = MJPEGStreamManager(log=log)
        app = web.Application()
        _ = app.add_routes(self._manager.routes())
        runner = WebAppRunner(app, log=log, port=self.config.port)
        self._thread = RunnerThread(runner, name=f"cameraio:{self.config.name}")
        self._thread.start()

        # TODO: Handle errors, like the port already being taken.
        self.state.stream_url = f"http://0.0.0.0:{self.config.port}/stream"
        self.state.snapshot_url = f"http://0.0.0.0:{self.config.port}/snapshot"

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


class UStreamerCameraConfig(BaseCameraConfig):
    pass


class UStreamerCamera:
    def __init__(self, config: UStreamerCameraConfig):
        super().__init__()
        self.config = config
        self.state = CameraState(name=self.config.name)

    async def start(self) -> CameraState:
        # TODO: Implementation
        # TODO: Figure out how to handle errors like ustreamer crashing/failing after startup?
        return self.state

    async def stop(self) -> CameraState:
        return self.state

    async def snapshot(self) -> Result[bytes, SnapshotError]:
        raise NotImplementedError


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
