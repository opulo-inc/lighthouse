# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import Any

from glimmer.common.fura import IWorkerContext
from glimmer.subsystems.settings import use_settings_section

from .machineio import IMachineIO, MachineIO, MachineIOState, log


def setup_worker(context: IWorkerContext) -> IMachineIO:
    machineio = MachineIO()

    machineio.on_state_changed(lambda state: context.fire_event("machineio.on_state_changed", state))
    machineio.on_connected(lambda port: context.fire_event("machineio.on_connected", port))
    machineio.on_disconnected(lambda error: context.fire_event("machineio.on_disconnected", error))

    context.register_command("machineio.get_state", machineio.get_state)
    context.register_command("machineio.connect", machineio.connect)
    context.register_command("machineio.send", lambda cmd: machineio.gcodeio().send(cmd))
    context.listen("on_stop", lambda: machineio.disconnect())

    # Try to connect to the port specified in settings when they get loaded.
    listen_settings, save_settings = use_settings_section(context, "machineio")

    def handle_settings(section: dict[str, Any]):
        state: MachineIOState = context.execute_command("machineio.get_state").result()
        port = section.get("port", state.port)
        if not port or port == state.port:
            return

        log.debug(f"connecting to port {port} from settings")
        context.execute_command("machineio.connect", port=port)

    listen_settings(handle_settings)

    # Save the settings when the machine successfully connects.
    machineio.on_connected(lambda port: save_settings(dict(port=port)))

    return machineio
