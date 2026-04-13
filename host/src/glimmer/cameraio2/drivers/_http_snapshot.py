# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio

import aiohttp

from glimmer.cameraio2.model.errors import SnapshotError
from glimmer.common import canvas2d
from glimmer.common.result import Err, Ok, Result


def snapshot(snapshot_url: str) -> Result[canvas2d.ImageBitmap, SnapshotError]:
    """Grabs a single frame from the camera from the specified snapshot URL.

    The URL is expected to return a JPEG image, like `ustreamer`'s `/snapshot` endpoint.
    """
    status, content = asyncio.run(_async_request(snapshot_url))

    if status != 200:
        return Err(SnapshotError(f"Request to {snapshot_url} failed with status {status}"))

    return Ok(canvas2d.ImageBitmap.load(content))


# TODO: Replace aiohttp usage here with niquests so we don't have to do this async silliness
async def _async_request(url: str) -> tuple[int, bytes]:
    async with aiohttp.ClientSession() as session, session.get(url) as resp:
        return resp.status, await resp.read()
