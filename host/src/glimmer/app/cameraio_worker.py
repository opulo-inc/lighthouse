# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Callable
from typing import override

from glimmer.cameraio import CameraControls, CameraControlValues, CameraIO, CameraIOState, CameraName, ICameraIO
from glimmer.common.canvas2d.types import IImageBitmap
from glimmer.common.fura import IWorkerContext
from glimmer.common.threading.promise import Promise


def setup(worker: IWorkerContext):
    cameraio = CameraIO()

    worker.call_soon(cameraio.startup)
    worker.listen("on_stop", cameraio.shutdown)

    #
    # Fura connections
    #

    worker.register_command("cameraio.get_state", cameraio.state)
    worker.register_command("cameraio.list_devices", cameraio.list_devices)
    worker.register_command("cameraio.set_settings", cameraio.set_settings)
    worker.register_command("cameraio.set_config", cameraio.set_config)
    worker.register_command("cameraio.set_controls", cameraio.set_controls)
    worker.register_command("cameraio.set_transforms", cameraio.set_transforms)
    worker.register_command("cameraio.get_snapshot", cameraio.take_snapshot)
    cameraio.on_state_changed(lambda state: worker.fire_event("cameraio.on_state_changed", state))


class CameraIOViaFuraAdapter(ICameraIO):
    """Adapter for talking to a CameraIO instance over Fura"""

    def __init__(self, execute_command: Callable[..., Promise]):
        super().__init__()
        self._execute_command = execute_command

    @override
    def state(self) -> CameraIOState:
        return self._execute_command("cameraio.get_state").result()

    @override
    def set_controls(self, camera: CameraName, controls: CameraControlValues) -> CameraControls:
        return self._execute_command("cameraio.set_controls", camera=camera, controls=controls).result()

    @override
    def take_snapshot(self, camera: CameraName) -> IImageBitmap:
        return self._execute_command("cameraio.take_snapshot", camera=camera).result()
