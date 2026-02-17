# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# TODO: This is a basic, temporary shim to expose CameraIO state needed for just the camera preview stuff, CameraIO
# should eventually be refactored to better match the rest of the app's architecture and this shim should be replaced
# with something better.

from __future__ import annotations

from collections.abc import AsyncGenerator
from dataclasses import dataclass
from typing import Final

from glimmer.cameraio import CameraIOState
from glimmer.cameraio.cameraio import ICameraIO
from glimmer.common.event_stream import stream
from glimmer.dogfood.common import rpc


@rpc.controller(prefix="cameraio")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    cameraio: Final[ICameraIO]

    @rpc.method
    async def get(self) -> CameraIOState:
        return self.cameraio.state()

    @rpc.notifier
    async def changed(self) -> AsyncGenerator[CameraIOState]:
        yield await self.get()

        with stream(self.cameraio.on_state_changed) as events:
            async for state in events:
                yield state
