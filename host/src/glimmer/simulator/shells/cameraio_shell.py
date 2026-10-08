# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from dataclasses import dataclass, field
from typing import override

from glimmer.cameraio import CameraControls, CameraControlValues, CameraIOState, CameraName, ICameraIO, SnapshotError
from glimmer.cameraio.cameraio import CameraIOSettings
from glimmer.cameraio.types import CameraState
from glimmer.common.canvas2d import IImageBitmap
from glimmer.common.events import Emitter, IListenable
from glimmer.simulator.simulator import Simulator


@dataclass(kw_only=True)
class CameraIOShell(ICameraIO):
    """A simple shell that uses the simulator's visualizer to provide an `ICameraIO` interface.

    This is current a very basic implementation and doesn't support all of `CameraIO`'s features by a longshot.
    """

    simulator_: Simulator = field(repr=False)
    state_: CameraIOState = field(
        default_factory=lambda: CameraIOState(
            top=CameraState(
                is_streaming=True,
                stream_url="http://simulator.local/top",
            ),
            bottom=CameraState(
                is_streaming=True,
                stream_url="http://simulator.local/bottom",
            ),
        )
    )

    # TODO: HACK: Dummy event to please the ICameraIO interface, CameraIOShell doesn't change state or emit events,
    # so this is fine for the time being, and it's mostly to patch over the CameraIO still using SimpleObservableState
    # instead of more recent patterns like ChangeNotifier.
    on_state_changed: IListenable[CameraIOState] = field(init=False, repr=False, default_factory=Emitter)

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
    def apply_settings(self, settings: CameraIOSettings | None = None):
        pass

    @override
    def connect_camera(self, camera_name: CameraName, device: str | None) -> CameraState:
        raise NotImplementedError

    @override
    def list_devices(self):
        return []
