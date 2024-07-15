# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from blinker import Signal

from glimmer.app.registry import REGISTRY
from glimmer.common import logging
from glimmer.common.subsystem import SimpleSubsystem
from glimmer.machine.rs485 import RS485, AbstractRS485
from glimmer.photon.protocol.photon import PhotonState
from glimmer.services.dispatcher import DispatcherSubsystem
from glimmer.services.gcodeio import GCodeIOSubsystem
from glimmer.services.gcodeio import events as gcodeio_events

from .protocol import Photon

log = logging.bind(prefix="photon")


class PhotonSubsystem(SimpleSubsystem):
    _rs485: AbstractRS485 | None = None
    _real_photon: Photon | None = None
    _proxy_photon: Photon | None = None

    state: PhotonState
    state_changed: Signal

    def __init__(self):
        super().__init__()
        self.state = PhotonState()
        self.state_changed = Signal()

        _ = gcodeio_events.connected.connect(self._handle_gcodeio_connected)
        _ = gcodeio_events.disconnected.connect(receiver=self._handle_gcodeio_disconnected)

    @property
    def photon(self):
        return self._proxy_photon

    def update_state(self):
        if not self._real_photon:
            return self.state
        self.state = self._real_photon.state
        _ = self.state_changed.send(self, state=self.state)
        return self.state

    def _handle_gcodeio_connected(self, sender: GCodeIOSubsystem, *, port: str):
        io = sender.gcodeio
        if not io:
            return

        # TODO: Handle cleaning up any existing Photon object
        # TODO: Re-evaluate if we even need to use the dispatcher in this layer
        dispatcher = REGISTRY.get(DispatcherSubsystem)
        self._rs485 = RS485(io)
        self._real_photon = Photon(self._rs485)
        self._proxy_photon = dispatcher.proxy(self._real_photon)

        _ = self._real_photon.state_changed.connect(self._handle_photon_state_changed)
        log.success("connected")
        _ = self.update_state()

    def _handle_gcodeio_disconnected(self):
        _ = self.update_state()

    def _handle_photon_state_changed(self, sender, state):
        _ = self.update_state()
