# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import override

from glimmer.common.aio.tasks import sleep_forever

from ._base_camera import BaseCamera
from .types import CameraError


class NullCamera(BaseCamera):
    @override
    async def run(self):
        await sleep_forever()

    @override
    async def snapshot(self) -> bytes:
        msg = "not configured"
        raise CameraError(msg)
