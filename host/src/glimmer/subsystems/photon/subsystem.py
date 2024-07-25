# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common import logging
from glimmer.common.fura import IServiceContext
from glimmer.subsystems.machineio.subsystem import MachineIO

from .protocol import Photon, PhotonState

log = logging.bind(prefix="photon")


class _PhotonSubsystem:
    def __init__(self, context: IServiceContext, machineio: MachineIO):
        super().__init__()
        self.photon: Photon | None = None
        self.state = PhotonState()
        self.machineio = machineio
        self.context = context

    def update_state(self):
        if not self.photon:
            return
        self.state = self.photon.state
        self.context.fire_event("photon.on_state_changed", self.state)

    def handle_machineio_connected(self, port: str):
        rs485io = self.machineio.rs485io()
        if not rs485io:
            return

        # TODO: Handle cleaning up any existing Photon object
        self.photon = Photon(rs485io)

        _ = self.photon.on_state_changed.connect(self._handle_photon_state_changed)
        log.success("connected")
        self.update_state()

    def handle_machineio_disconnected(self):
        log.info("disconnected")
        _ = self.update_state()

    def _handle_photon_state_changed(self, sender, state):
        _ = self.update_state()

    def ensure_photon(self):
        # TODO: Figure out how best to communicate this to the RPC client
        if self.photon is None:
            msg = "Not connected or Photon not available"
            raise RuntimeError(msg)
        return self.photon


def setup_subsystem(context: IServiceContext, machineio: MachineIO):
    subsystem = _PhotonSubsystem(context, machineio)

    context.listen("machineio.on_connected", subsystem.handle_machineio_connected)
    context.listen("machineio.on_disconnected", subsystem.handle_machineio_disconnected)

    context.register_command("photon.get_state", lambda: subsystem.state)
    context.register_command("photon.get_uuid", lambda addr: subsystem.ensure_photon().get_uuid(addr))
    context.register_command("photon.scan", lambda start, end: subsystem.ensure_photon().scan(start, end))
    context.register_command(
        "photon.get_protocol_version", lambda addr: subsystem.ensure_photon().get_protocol_version(addr)
    )
    context.register_command("photon.initialize", lambda addr, uuid: subsystem.ensure_photon().initialize(addr, uuid))
    context.register_command("photon.identify", lambda uuid: subsystem.ensure_photon().identify(uuid))
    context.register_command("photon.get_address", lambda uuid: subsystem.ensure_photon().identify(uuid))
    context.register_command("photon.find_uninitialized", lambda: subsystem.ensure_photon().find_uninitialized())
    context.register_command(
        "photon.program_floor_address", lambda uuid, addr: subsystem.ensure_photon().program_floor_address(uuid, addr)
    )
    context.register_command("photon.feed", lambda addr, distance: subsystem.ensure_photon().feed(addr, distance))
    context.register_command("photon.feed_status", lambda addr: subsystem.ensure_photon().feed_status(addr))
