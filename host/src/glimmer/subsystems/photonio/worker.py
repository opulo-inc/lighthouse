# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common.fura import IWorkerContext
from glimmer.subsystems.machineio import IMachineIO

from .protocol import Photon


def setup_worker(context: IWorkerContext, machineio: IMachineIO):
    photonio = Photon(machineio.rs485io())

    # machineio.on_connected(lambda _: photonio.connect(machineio.rs485io()))
    # machineio.on_disconnected(lambda _: photonio.disconnect())

    photonio.on_state_changed(lambda state: context.fire_event("photonio.on_state_changed", state))
    # photonio.on_connected(lambda: context.fire_event("photonio.on_connected"))
    # photonio.on_disconnected(lambda: context.fire_event("photonio.on_disconnected"))

    context.register_command("photonio.get_state", lambda: photonio.state)
    context.register_command("photonio.get_uuid", photonio.get_uuid)
    context.register_command("photonio.scan", photonio.scan)
    context.register_command("photonio.get_protocol_version", photonio.get_protocol_version)
    context.register_command("photonio.initialize", photonio.initialize)
    context.register_command("photonio.identify", photonio.identify)
    context.register_command("photonio.get_address", photonio.get_address)
    context.register_command("photonio.find_uninitialized", photonio.find_uninitialized)
    context.register_command("photonio.program_floor_address", photonio.program_floor_address)
    context.register_command("photonio.feed", photonio.feed)
    context.register_command("photonio.feed_status", photonio.feed_status)
