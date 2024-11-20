# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import Any

from glimmer.common import logging
from glimmer.common.fura import IWorkerContext
from glimmer.machineio import LumenMotionController, MarlinI2CIO, MarlinRS485IO, SerialGCodeIO
from glimmer.photonio import PhotonIO
from glimmer.subsystems.settings import use_settings_section


def setup(worker: IWorkerContext):
    # MachineIO is gcodeio, rs485io, i2cio, photonio, and motion
    gcodeio = SerialGCodeIO()
    i2cio = MarlinI2CIO(gcodeio)
    rs485io = MarlinRS485IO(gcodeio)
    photonio = PhotonIO(rs485io)
    motion = LumenMotionController(gcodeio, i2cio)

    # TODO: This is a little less tidy than I like. `motion.connect` can't be passed directly to gcodeio.on_connected
    # because it gets called from a different thread (typically the serial reader/writer thread). Ferrying it through
    # context.call_soon ensures that it gets called from the worker's thread. Not sure how to tackle this, maybe making
    # gcodeio's events buffered and manually pumped? Not sure.
    gcodeio.on_connected(lambda port: worker.call_soon(motion.connect))

    #
    # Fura connections
    #

    # GCodeIO
    gcodeio.on_state_changed(lambda state: worker.fire_event("gcodeio.on_state_changed", state))
    gcodeio.on_connected(lambda port: worker.fire_event("gcodeio.on_connected", port))
    gcodeio.on_disconnected(lambda error: worker.fire_event("gcodeio.on_disconnected", error))
    worker.register_command("gcodeio.get_state", gcodeio.state)
    worker.register_command("gcodeio.connect", gcodeio.connect_to_port)
    worker.register_command("gcodeio.disconnect", lambda: gcodeio.disconnect())
    worker.register_command("gcodeio.send", lambda cmd: gcodeio.send(cmd).result())
    worker.listen("on_stop", gcodeio.disconnect)

    # PhotonIO
    photonio.on_state_changed(lambda state: worker.fire_event("photonio.on_state_changed", state))
    worker.register_command("photonio.get_state", photonio.state)
    worker.register_command("photonio.get_uuid", photonio.get_uuid)
    worker.register_command("photonio.scan", photonio.scan)
    worker.register_command("photonio.get_protocol_version", photonio.get_protocol_version)
    worker.register_command("photonio.initialize", photonio.initialize)
    worker.register_command("photonio.identify", photonio.identify)
    worker.register_command("photonio.get_address", photonio.get_address)
    worker.register_command("photonio.find_uninitialized", photonio.find_uninitialized)
    worker.register_command("photonio.program_floor_address", photonio.program_floor_address)
    worker.register_command("photonio.feed", photonio.feed)
    worker.register_command("photonio.feed_status", photonio.feed_status)

    # Motion
    motion.on_state_changed(lambda state: worker.fire_event("motion.on_state_changed", state))
    worker.register_command("motion.get_state", motion.state)
    worker.register_command("motion.read_firmware_info", motion.read_firmware_info)
    worker.register_command("motion.read_debug_info", motion.read_debug_info)
    worker.register_command("motion.home", motion.home)
    worker.register_command("motion.move", motion.move)
    worker.register_command("motion.safe_z", motion.safe_z)
    worker.register_command("motion.finish_moves", motion.finish_moves)
    worker.register_command("motion.read_position", motion.read_position)
    worker.register_command("motion.enable_movement", motion.enable_movement)
    worker.register_command("motion.disable_movement", motion.disable_movement)
    worker.register_command("motion.set_light", motion.set_light)
    worker.register_command("motion.enable_pump", motion.enable_pump)
    worker.register_command("motion.disable_pump", motion.disable_pump)
    worker.register_command("motion.enable_valve", motion.enable_valve)
    worker.register_command("motion.disable_valve", motion.disable_valve)
    worker.register_command("motion.read_pressure", motion.read_pressure)

    #
    # Settings
    #

    # Try to connect to the port specified in settings when they get loaded.
    listen_settings, save_settings = use_settings_section(worker, "machineio")

    def handle_settings(section: dict[str, Any]):
        state = gcodeio.state()
        port = section.get("port", state.port)
        if not port or port == state.port:
            return

        logging.bind(prefix="gcodeio").debug(f"connecting to port {port} from settings")
        gcodeio.connect_to_port(port=port)

    listen_settings(handle_settings)

    # Save the settings when the machine successfully connects.
    gcodeio.on_connected(lambda port: save_settings(dict(port=port)))

    return gcodeio, i2cio, rs485io, photonio, motion
