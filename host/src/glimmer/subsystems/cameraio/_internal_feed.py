# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import ByteString
from typing import override

from aiohttp import web

from glimmer.common import logging
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.result import Err, Ok, Result
from glimmer.common.web.mjpeg import MJPEGStreamManager
from glimmer.common.web.runner import WebAppRunner

from .types import BaseCameraConfig, CameraState, ICamera, SnapshotError


class InternalFeedConfig(BaseCameraConfig):
    port: int


class InternalFeed(ICamera):
    def __init__(self, config: InternalFeedConfig):
        super().__init__()
        self.config = config
        self.state = CameraState(name=self.config.name)
        self._thread = None
        self._manager = None

    @override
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

    @override
    async def stop(self) -> CameraState:
        if self._thread:
            self._thread.stop()
            self._thread = None
            self._manager = None

        self.state = CameraState(name=self.config.name, connected=False)
        return self.state

    @override
    async def snapshot(self) -> Result[bytes, SnapshotError]:
        if self._manager is None:
            return Err(SnapshotError("not started"))

        return Ok(bytes(self._manager.frame))

    async def send_frame(self, frame: ByteString):
        if self._thread is None or self._manager is None:
            return

        self._thread.run_in_loop(self._manager.send_frame(frame))
