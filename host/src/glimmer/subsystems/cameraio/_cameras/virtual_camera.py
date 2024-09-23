# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from collections.abc import ByteString
from typing import Literal, override

from aiohttp import web

from glimmer.common import logging
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.mjpeg import MJPEGStream
from glimmer.common.result import Err, Ok, Result
from glimmer.common.web.runner import WebAppRunner
from glimmer.subsystems.cameraio._v4l2.controls import make_example_controls

from ._base_camera import BaseCamera
from .types import BaseDeviceSettings, CameraError, CameraState, ControlInfo, Controls, ControlValues, SnapshotError


class VirtualCameraDeviceSettings(BaseDeviceSettings):
    driver: Literal["virtual"] = "virtual"
    port: int = 9010


class VirtualCamera(BaseCamera):
    def __init__(self, name: str, device_settings: VirtualCameraDeviceSettings):
        super().__init__()
        self.name = name
        self.device_settings = device_settings
        self.state = CameraState(device=self.name)

        self._log = logging.bind(prefix=f"cameraio:{self.name}")
        self._manager = MJPEGStream(log=self._log)

        app = web.Application()
        _ = app.add_routes(self._manager.routes())
        runner = WebAppRunner(app, log=self._log, port=self.device_settings.port)
        self._thread: RunnerThread = RunnerThread(runner, name=f"cameraio:{self.name}")

    @override
    async def run(self) -> Result[None, CameraError]:
        thread = self._thread

        self.reset_state()

        thread.start()

        self.update_state(
            connected=True,
            stream_url=f"http://0.0.0.0:{self.device_settings.port}/stream",
            snapshot_url=f"http://0.0.0.0:{self.device_settings.port}/snapshot",
        )

        try:
            # Note: shield is needed to prevent the thread's promise from being tainted by CancelledError
            await asyncio.shield(thread.promise)

        finally:
            self.reset_state()

            if thread.is_alive:
                thread.stop()

            if thread.promise.rejected:
                self._log.error("serving thread failed", error=thread.promise.error)
                self.update_state(error=str(thread.promise.error))
            else:
                self.update_state(error=None)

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

    @override
    async def read_controls(self) -> Result[Controls, CameraError]:
        if self.state.controls is None:
            self.update_state(controls=make_example_controls())
        assert self.state.controls is not None
        return Ok(self.state.controls)

    @override
    async def write_controls(self, values: ControlValues) -> Result[Controls, CameraError]:
        controls = self.state.controls or make_example_controls()

        for name, _ in values.model_fields.items():
            value: int | None = getattr(values, name, None)
            control: ControlInfo | None = getattr(controls, name, None)
            if control is None or not control.writeable:
                continue
            setattr(controls, name, value)

        self.update_state(controls=controls)
        return await self.read_controls()
