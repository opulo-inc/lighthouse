# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from blinker import Signal

from glimmer.common import logging
from glimmer.subsystems import gcodeio

from .protocol import Photon, PhotonState

log = logging.bind(prefix="photon")


class PhotonSubsystem:
    _rs485io: gcodeio.MarlinRS485IO | None = None
    _photon: Photon | None = None

    state: PhotonState
    state_changed: Signal

    def __init__(self):
        super().__init__()
        self.state = PhotonState()
        self.state_changed = Signal()

        _ = gcodeio.events.connected.connect(self._handle_gcodeio_connected)
        _ = gcodeio.events.disconnected.connect(receiver=self._handle_gcodeio_disconnected)

    @property
    def photon(self):
        return self._photon

    def update_state(self):
        if not self._photon:
            return self.state
        self.state = self._photon.state
        _ = self.state_changed.send(self, state=self.state)
        return self.state

    def _handle_gcodeio_connected(self, sender: gcodeio.GCodeIOSubsystem, *, port: str):
        io = sender.gcodeio
        if not io:
            return

        # TODO: Handle cleaning up any existing Photon object
        self._rs485io = gcodeio.MarlinRS485IO(io)
        self._photon = Photon(self._rs485io)

        _ = self._photon.state_changed.connect(self._handle_photon_state_changed)
        log.success("connected")
        _ = self.update_state()

    def _handle_gcodeio_disconnected(self):
        _ = self.update_state()

    def _handle_photon_state_changed(self, sender, state):
        _ = self.update_state()


def setup_subsystem(context):
    from .rpc import PhotonRPC

    subsystem = PhotonSubsystem()
    context.register_subsystem(PhotonSubsystem, subsystem)
    context.register_rpc(PhotonRPC(subsystem))

    return subsystem
