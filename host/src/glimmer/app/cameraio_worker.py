# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.cameraio import CameraIO
from glimmer.common.fura import IWorkerContext


def setup(worker: IWorkerContext):
    cameraio = CameraIO()

    # Hmmm
    worker.call_soon(cameraio.startup)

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
    worker.listen("on_stop", cameraio.shutdown)
