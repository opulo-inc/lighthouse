# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.common.result import Result

from .types import BaseCameraConfig, CameraState, SnapshotError


class UStreamerCameraConfig(BaseCameraConfig):
    pass


class UStreamerCamera:
    def __init__(self, config: UStreamerCameraConfig):
        super().__init__()
        self.config = config
        self.state = CameraState(name=self.config.name)

    async def start(self) -> CameraState:
        # TODO: Implementation
        # TODO: Figure out how to handle errors like ustreamer crashing/failing after startup?
        return self.state

    async def stop(self) -> CameraState:
        return self.state

    async def snapshot(self) -> Result[bytes, SnapshotError]:
        raise NotImplementedError
