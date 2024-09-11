# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Literal, override

import aiohttp
import blinker

from glimmer.common.result import Err, Ok, Result

from .types import (
    BaseDeviceSettings,
    CameraError,
    CameraState,
    ICamera,
    SnapshotError,
)


class HTTPCameraDeviceSettings(BaseDeviceSettings):
    driver: Literal["http"] = "http"
    url: str


class HTTPCamera(ICamera):
    def __init__(self, name: str, device_settings: HTTPCameraDeviceSettings):
        super().__init__()
        self.device_settings = device_settings
        self.state = CameraState(device=f"{name}@{device_settings.url}")
        self.on_state_changed = blinker.Signal()
        self._session = None

    @override
    async def start(self) -> Result[None, CameraError]:
        self.state.reset()
        _ = self.on_state_changed.send(self.state)

        self._session = aiohttp.ClientSession()

        self.state.snapshot_url = f"{self.device_settings.url}/snapshot"
        self.state.stream_url = f"{self.device_settings.url}/stream"
        self.state.connected = True
        _ = self.on_state_changed.send(self.state)

        return Ok()

    @override
    async def stop(self) -> Result[None, CameraError]:
        if self._session is not None:
            await self._session.close()
            self._session = None

        self.state.reset()
        _ = self.on_state_changed.send(self.state)

        return Ok()

    @override
    async def snapshot(self) -> Result[bytes, SnapshotError]:
        if self._session is None or not self.state.snapshot_url:
            return Err(SnapshotError("not connected"))

        async with self._session.get(self.state.snapshot_url) as resp:
            if resp.status != 200:
                return Err(SnapshotError(f"request failed, status code {resp.status}"))

            return Ok(await resp.read())
