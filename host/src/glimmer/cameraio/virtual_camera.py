# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from collections.abc import ByteString
from typing import override

from aiohttp import web

from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.web.runner import WebAppRunner

from ._base_camera import BaseCamera
from .errors import NoDeviceSnapshotError
from .mjpeg import MJPEGStream
from .types import CameraControlInfo, CameraControls, CameraControlValues, CameraSettings
from .v4l2.controls import make_example_controls


class VirtualCamera(BaseCamera):
    def __init__(self, name: str, settings: CameraSettings):
        super().__init__(name, settings)

        self._manager = MJPEGStream(log=self.log)
        app = web.Application()
        _ = app.add_routes(self._manager.routes())
        runner = WebAppRunner(app, log=self.log, port=self.settings.driver.port or 9090)
        self._thread: RunnerThread = RunnerThread(runner, name=f"cameraio:{self.name}")

    @override
    async def run(self):
        driver = self.settings.driver
        thread = self._thread

        self.reset_state()

        thread.start()

        self.update_state(
            connected=True,
            stream_url=f"http://0.0.0.0:{driver.port}/stream",
            snapshot_url=f"http://0.0.0.0:{driver.port}/snapshot",
        )

        _ = await self.set_controls(self.settings.controls)

        try:
            # Note: shield is needed to prevent the thread's promise from being tainted by CancelledError
            await asyncio.shield(thread.promise)

        finally:
            self.reset_state()

            if thread.is_alive:
                thread.stop()

            if thread.promise.rejected:
                self.log.error("serving thread failed", error=thread.promise.error)
                self.update_state(error=str(thread.promise.error))
            else:
                self.update_state(error=None)

    @override
    async def snapshot(self) -> bytes:
        if not self.state().connected:
            raise NoDeviceSnapshotError()

        snapshot = bytes(self._manager.frame)
        return super().apply_image_transforms(snapshot)

    async def send_frame(self, frame: ByteString):
        if not self._thread or not self._thread.is_alive:
            # TODO: We shouldn't error here, but maybe log?
            return

        self._thread.run_in_loop(self._manager.send_frame(frame))

    @override
    async def get_controls(self) -> CameraControls:
        state = self.state()
        if state.controls is None:
            self.update_state(controls=make_example_controls())
        assert state.controls is not None
        return state.controls

    @override
    async def set_controls(self, values: CameraControlValues) -> CameraControls:
        controls = self.state().controls or make_example_controls()

        for name, _ in CameraControls.model_fields.items():
            if name == "other":
                for k, info in controls.other.items():
                    info.value = values.other.get(k, info.value)
                continue

            info: CameraControlInfo = getattr(controls, name)
            info.value = getattr(values, name, info.value)

        self.update_state(controls=controls)
        return await self.get_controls()
