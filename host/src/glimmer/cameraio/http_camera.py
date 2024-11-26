# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import override

import aiohttp

from glimmer.common.aio.tasks import sleep_forever

from ._base_camera import BaseCamera
from .errors import NoDeviceSnapshotError, SnapshotError
from .types import CameraSettings


class HTTPCamera(BaseCamera):
    def __init__(self, name: str, settings: CameraSettings):
        super().__init__(
            name,
            settings,
            device=f"{settings.url}",
        )
        self._session = None

    @override
    async def run(self):
        self.reset_state()

        self._session = aiohttp.ClientSession()

        self.update_state(
            connected=True,
            snapshot_url=f"{self.settings.url}/snapshot",
            stream_url=f"{self.settings.url}/stream",
        )

        try:
            await sleep_forever()

        finally:
            self.reset_state()
            await self._session.close()
            self._session = None

    @override
    async def snapshot(self) -> bytes:
        if self._session is None or not self.state.snapshot_url:
            raise NoDeviceSnapshotError()

        async with self._session.get(self.state.snapshot_url) as resp:
            if resp.status != 200:
                raise HTTPRequestSnapshotError(resp.status)

            snapshot = await resp.read()

        return super().apply_image_transforms(snapshot)


class HTTPRequestSnapshotError(SnapshotError):
    def __init__(self, status):
        super().__init__(f"Snapshot failed due to http error: {status}")
