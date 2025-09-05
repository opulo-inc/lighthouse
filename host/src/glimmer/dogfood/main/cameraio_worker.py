# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Callable
from dataclasses import dataclass
from typing import override

from glimmer.cameraio import (
    CameraControls,
    CameraControlValues,
    CameraIO,
    CameraIOSettings,
    CameraIOState,
    CameraName,
    ICameraIO,
)
from glimmer.common.canvas2d import IImageBitmap
from glimmer.common.fura import IWorkerContext
from glimmer.common.threading.promise import Promise


def setup(worker: IWorkerContext, settings: CameraIOSettings) -> ICameraIO:
    cameraio = CameraIO(settings=settings)

    worker.call_soon(cameraio.startup)
    worker.listen("on_stop", cameraio.shutdown)

    #
    # Fura connections
    #

    worker.register_command("cameraio.get_state", cameraio.state)
    worker.register_command("cameraio.list_devices", cameraio.list_devices)
    worker.register_command("cameraio.set_camera_settings", cameraio.set_camera_settings)
    worker.register_command("cameraio.set_camera_config", cameraio.set_camera_config)
    worker.register_command("cameraio.set_camera_controls", cameraio.set_camera_controls)
    worker.register_command("cameraio.set_camera_transforms", cameraio.set_camera_transforms)
    worker.register_command("cameraio.take_snapshot", cameraio.take_snapshot)

    # HACK: Using a lambda because the RPC worker tries to create a request model for IImageBitmap which fails and breaks things.
    # The lambda disables checking.
    worker.register_command("cameraio.set_vision_snapshot", lambda snapshot: cameraio.set_vision_snapshot(snapshot))
    worker.register_command("cameraio.get_vision_snapshot_url", cameraio.get_vision_snapshot_url)

    cameraio.on_state_changed(lambda state: worker.fire_event("cameraio.on_state_changed", state))

    return CameraIOViaFuraAdapter(worker.execute_command)


@dataclass(frozen=True)
class CameraIOViaFuraAdapter(ICameraIO):
    """Adapter for talking to a CameraIO instance over Fura"""

    execute_command: Callable[..., Promise]

    @override
    def state(self) -> CameraIOState:
        return self.execute_command("cameraio.get_state").result()

    @override
    def set_camera_controls(self, camera: CameraName, controls: CameraControlValues) -> CameraControls:
        return self.execute_command("cameraio.set_camera_controls", camera=camera, controls=controls).result()

    @override
    def take_snapshot(self, camera: CameraName) -> IImageBitmap:
        return self.execute_command("cameraio.take_snapshot", camera=camera).result()

    @override
    def set_vision_snapshot(self, snapshot: IImageBitmap):
        return self.execute_command("cameraio.set_vision_snapshot", snapshot=snapshot).result()

    @override
    def get_vision_snapshot_url(self) -> str | None:
        return self.execute_command("cameraio.get_vision_snapshot_url").result()
