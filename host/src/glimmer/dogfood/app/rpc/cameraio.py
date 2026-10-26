# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

# TODO: This is a basic, temporary shim to expose CameraIO state needed for just the camera preview stuff, CameraIO
# should eventually be refactored to better match the rest of the app's architecture and this shim should be replaced
# with something better.

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from glimmer.cameraio import CameraIOState
from glimmer.cameraio.cameraio import ICameraIO
from glimmer.dogfood.common import rpc


@rpc.controller(prefix="cameraio")
@dataclass(kw_only=True, slots=True, frozen=True)
class Controller:
    rpcsvc: Final[rpc.IService]
    cameraio: Final[ICameraIO]

    def __post_init__(self):
        def notify_changed(state: CameraIOState):
            self.rpcsvc.notify("cameraio", state)

        notify_changed(self.cameraio.state())
        self.cameraio.on_state_changed.add_listener(notify_changed)

    @rpc.method
    async def get(self) -> CameraIOState:
        return self.cameraio.state()
