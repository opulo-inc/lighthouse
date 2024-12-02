# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import Any

from glimmer.cameraio import CameraIO
from glimmer.cameraio.cameraio import CameraIOState
from glimmer.common.fura import IWorkerContext
from glimmer.subsystems.settings import use_settings_section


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

    #
    # Settings
    #

    # Try to set up cameras once settings get loaded.
    listen_settings, save_settings = use_settings_section(worker, "cameraio")
    listener = None

    def get_and_save_settings(state: CameraIOState):
        save_settings(cameraio.save_settings())

    def handle_settings(section: dict[str, Any]):
        cameraio.load_settings(section)

        # TODO: This is a hack to prevent a dumb loop where loading the settings causes them to save, which causes them
        # to load again, etc. Once the settings system has been revisited this should go away.
        nonlocal listener
        if not listener:
            listener = cameraio.on_state_changed(get_and_save_settings)

    listen_settings(handle_settings)
