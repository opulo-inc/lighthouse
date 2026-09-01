# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import httpx2

from glimmer.cameraio2.model.errors import SnapshotError
from glimmer.common import canvas2d
from glimmer.common.result import Err, Ok, Result


def snapshot(snapshot_url: str) -> Result[canvas2d.ImageBitmap, SnapshotError]:
    """Grabs a single frame from the camera from the specified snapshot URL.

    The URL is expected to return a JPEG image, like `ustreamer`'s `/snapshot` endpoint.
    """
    try:
        resp = httpx2.get(
            snapshot_url,
            follow_redirects=True,
            timeout=3.0,
        )
    except httpx2.TimeoutException:
        return Err(SnapshotError(f"Request to {snapshot_url} timed out"))

    if resp.status_code != 200:
        return Err(SnapshotError(f"Request to {snapshot_url} failed with status {resp.status_code}"))

    return Ok(
        canvas2d.ImageBitmap.load(
            resp.content,
        )
    )
