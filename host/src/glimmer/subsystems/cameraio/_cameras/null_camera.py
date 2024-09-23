# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import override

from glimmer.common.aio.tasks import sleep_forever
from glimmer.common.result import Err, Ok, Result

from ._base_camera import BaseCamera
from .types import CameraError


class NullCamera(BaseCamera):
    @override
    async def run(self) -> Result[None, CameraError]:
        await sleep_forever()
        return Ok()

    @override
    async def snapshot(self) -> Result[bytes, CameraError]:
        return Err(CameraError("not configured"))
