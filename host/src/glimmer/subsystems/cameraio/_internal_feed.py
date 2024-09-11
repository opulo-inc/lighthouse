# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import ByteString
from typing import Literal, override

import blinker
from aiohttp import web

from glimmer.common import logging
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.result import Err, Ok, Result
from glimmer.common.threading.promise import Promise
from glimmer.common.web.mjpeg import MJPEGStreamManager
from glimmer.common.web.runner import WebAppRunner

from .types import (
    BaseDeviceSettings,
    CameraError,
    CameraState,
    ICamera,
    SnapshotError,
)


class InternalFeedDeviceSettings(BaseDeviceSettings):
    driver: Literal["internal"] = "internal"
    port: int = 9010


class InternalFeed(ICamera):
    def __init__(self, name: str, device_settings: InternalFeedDeviceSettings):
        super().__init__()
        self.name = name
        self.device_settings = device_settings
        self.state = CameraState(device=self.name)
        self.on_state_changed = blinker.Signal()

        self._log = logging.bind(prefix=f"cameraio:{self.name}")
        self._manager = MJPEGStreamManager(log=self._log)

        app = web.Application()
        _ = app.add_routes(self._manager.routes())
        runner = WebAppRunner(app, log=self._log, port=self.device_settings.port)
        self._thread: RunnerThread = RunnerThread(runner, name=f"cameraio:{self.name}")

    def _handle_thread_settled(self, promise: Promise):
        self.state.connected = self._thread.is_alive

        if promise.rejected:
            self.state.error = str(promise.error)
            self._log.error("serving thread failed", error=promise.error)

        _ = self.on_state_changed.send()

    @override
    async def start(self) -> Result[None, CameraError]:
        self.state.connected = False
        self.state.error = None
        _ = self.on_state_changed.send()

        self._thread.promise.add_settled_callback(self._handle_thread_settled)
        self._thread.start()

        self.state.stream_url = f"http://0.0.0.0:{self.device_settings.port}/stream"
        self.state.snapshot_url = f"http://0.0.0.0:{self.device_settings.port}/snapshot"
        self.state.connected = True
        _ = self.on_state_changed.send()

        return Ok()

    @override
    async def stop(self) -> Result[None, CameraError]:
        if self._thread:
            self._thread.stop()
            del self._thread

        self.state.reset()
        _ = self.on_state_changed.send()

        return Ok()

    @override
    async def snapshot(self) -> Result[bytes, SnapshotError]:
        if not self.state.connected:
            return Err(SnapshotError("not running"))

        return Ok(bytes(self._manager.frame))

    async def send_frame(self, frame: ByteString):
        if not self._thread or not self._thread.is_alive:
            # TODO: We shouldn't error here, but maybe log?
            return

        self._thread.run_in_loop(self._manager.send_frame(frame))
