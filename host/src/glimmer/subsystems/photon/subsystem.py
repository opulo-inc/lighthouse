# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.app.registry import REGISTRY
from glimmer.common import logging
from glimmer.common.fura import IServiceContext
from glimmer.subsystems import gcodeio
from glimmer.subsystems.rpc.subsystem import RPCServerSubsystem

from .protocol import Photon, PhotonState

log = logging.bind(prefix="photon")


class PhotonSubsystem:
    _photon: Photon | None = None
    state: PhotonState

    def __init__(self, context: IServiceContext):
        super().__init__()
        self.state = PhotonState()
        self._context = context

    @property
    def photon(self):
        return self._photon

    def update_state(self):
        if not self._photon:
            return self.state
        self.state = self._photon.state
        self._context.fire_event("photon.on_state_changed", self.state)
        return self.state

    def handle_gcodeio_connected(self, port: str):
        # TODO: This is gross, figure out a better way
        io = REGISTRY.get(gcodeio.GCodeIOSubsystem).rs485io
        if not io:
            return

        # TODO: Handle cleaning up any existing Photon object
        self._photon = Photon(io)

        _ = self._photon.on_state_changed.connect(self._handle_photon_state_changed)
        log.success("connected")
        _ = self.update_state()

    def handle_gcodeio_disconnected(self):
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


def setup_subsystem(context: IServiceContext):
    from glimmer.app.registry import REGISTRY

    from .rpc import PhotonRPC

    subsystem = PhotonSubsystem(context)

    context.listen("gcodeio.on_connected", subsystem.handle_gcodeio_connected)
    context.listen("gcodeio.on_disconnected", subsystem.handle_gcodeio_disconnected)

    context.register_command("photon.get_state", subsystem.update_state)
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

    # TODO: This should change once I figure out how RPCs should work.
    REGISTRY.get(RPCServerSubsystem).register(PhotonRPC(context))

    return subsystem
