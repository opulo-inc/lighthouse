# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass, field
from typing import override

from glimmer.cameraio import CameraControls, CameraControlValues, CameraIOState, CameraName, ICameraIO, SnapshotError
from glimmer.common.canvas2d import IImageBitmap
from glimmer.simulator.simulator import Simulator


@dataclass(kw_only=True)
class CameraIOShell(ICameraIO):
    """A simple shell that uses the simulator's visualizer to provide an `ICameraIO` interface.

    This is current a very basic implementation and doesn't support all of `CameraIO`'s features by a longshot.
    """

    simulator_: Simulator
    state_: CameraIOState = field(default_factory=CameraIOState)
    vision_snapshot_: IImageBitmap | None = None

    @override
    def state(self) -> CameraIOState:
        return self.state_

    @override
    def startup(self):
        pass

    @override
    def shutdown(self):
        pass

    @override
    def set_camera_controls(self, camera: CameraName, controls: CameraControlValues) -> CameraControls:
        raise NotImplementedError

    @override
    def take_snapshot(self, camera: CameraName) -> IImageBitmap:
        match camera:
            case "top":
                return self.simulator_.visualizer.render_top()
            case "bottom":
                return self.simulator_.visualizer.render_bottom()
            case _:
                raise SnapshotError()

    @override
    def set_vision_snapshot(self, snapshot: IImageBitmap):
        self.vision_snapshot_ = snapshot

    @override
    def get_vision_snapshot_url(self) -> str | None:
        return None
