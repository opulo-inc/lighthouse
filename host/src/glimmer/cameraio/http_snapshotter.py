# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio

import aiohttp

from .errors import SnapshotError


class HTTPSnapshotter:
    """A snapshotter that grabs an image from a specified URL.

    Useful for ustreamer-style programs where you can snag a snapshot by hitting `/snapshot`.
    """

    def __init__(self, snapshot_url: str):
        super().__init__()
        self.snapshot_url = snapshot_url

    def take_snapshot(self) -> bytes:
        # TODO: This will likely blow up when used in cameraio
        return asyncio.run(self._take_snapshot())

    async def _take_snapshot(self):
        async with aiohttp.ClientSession() as session, session.get(self.snapshot_url) as resp:
            if resp.status != 200:
                raise HTTPSnapshotError(url=self.snapshot_url, status=resp.status)

            return await resp.read()


class HTTPSnapshotError(SnapshotError):
    def __init__(self, url, status):
        super().__init__(f"snapshot failed due to http error {status} from {url}")
