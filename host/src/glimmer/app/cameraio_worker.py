# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import Any

from glimmer.cameraio import CameraIO
from glimmer.common.fura import AsyncWorkerContext
from glimmer.subsystems.settings import async_use_settings_section


def setup(context: AsyncWorkerContext):
    cameraio = CameraIO()
    context.run_soon(cameraio.run())

    #
    # Fura connections
    #
    context.register_command("cameraio.get_state", cameraio.state)
    context.register_command("cameraio.list_devices", cameraio.list_devices)
    context.register_command("cameraio.set_settings", cameraio.set_settings)
    context.register_command("cameraio.set_driver", cameraio.set_driver)
    context.register_command("cameraio.set_controls", cameraio.set_controls)
    context.register_command("cameraio.set_transforms", cameraio.set_transforms)
    context.register_command("cameraio.get_snapshot", cameraio.get_snapshot)
    cameraio.on_state_changed(lambda state: context.fire_event("cameraio.on_state_changed", state))

    #
    # Settings
    #

    # Set up cameras once settings get loaded.
    listen_settings, save_settings = async_use_settings_section(context, "cameraio")

    async def handle_settings(section: dict[str, Any]):
        await cameraio.load_settings(section)

    listen_settings(handle_settings)

    def get_and_save_settings(*args, **kwargs):
        save_settings(cameraio.save_settings())

    cameraio.on_state_changed(get_and_save_settings)
