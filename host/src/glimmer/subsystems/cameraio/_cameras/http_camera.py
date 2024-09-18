# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Literal, override

import aiohttp

from glimmer.common.aio.tasks import sleep_forever
from glimmer.common.result import Err, Ok, Result

from ._base_camera import BaseCamera
from .types import (
    BaseDeviceSettings,
    CameraError,
    CameraState,
    SnapshotError,
)


class HTTPCameraDeviceSettings(BaseDeviceSettings):
    driver: Literal["http"] = "http"
    url: str


class HTTPCamera(BaseCamera):
    def __init__(self, name: str, device_settings: HTTPCameraDeviceSettings):
        super().__init__()
        self.device_settings = device_settings
        self.state = CameraState(device=f"{name}@{device_settings.url}")
        self._session = None

    @override
    async def run(self) -> Result[None, CameraError]:
        self.reset_state()

        self._session = aiohttp.ClientSession()

        self.update_state(
            connected=True,
            snapshot_url=f"{self.device_settings.url}/snapshot",
            stream_url=f"{self.device_settings.url}/stream",
        )

        try:
            await sleep_forever()

        finally:
            self.reset_state()
            await self._session.close()
            self._session = None

        return Ok()

    @override
    async def snapshot(self) -> Result[bytes, SnapshotError]:
        if self._session is None or not self.state.snapshot_url:
            return Err(SnapshotError("not connected"))

        async with self._session.get(self.state.snapshot_url) as resp:
            if resp.status != 200:
                return Err(SnapshotError(f"request failed, status code {resp.status}"))

            return Ok(await resp.read())
