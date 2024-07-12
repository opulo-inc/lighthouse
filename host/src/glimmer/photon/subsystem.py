# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from typing import cast, override

from blinker import Signal

from glimmer.common import logging
from glimmer.common.subsystem import SimpleSubsystem
from glimmer.common.threading.deferred import DeferredObjectProxy, SequentialDispatcher, create_dispatcher_thread
from glimmer.common.threading.looping import LoopingThread
from glimmer.machine.rs485 import RS485, AbstractRS485
from glimmer.machine.subsystem import MachineSubsystem
from glimmer.photon.protocol.photon import PhotonState

from .protocol import Photon

log = logging.bind(prefix="photon")


class PhotonSubsystem(SimpleSubsystem):
    _dispatcher: SequentialDispatcher
    _dispatcher_thread: LoopingThread
    _rs485: AbstractRS485 | None = None
    _photon: Photon | None = None
    _photon_proxy: DeferredObjectProxy | None = None

    state: PhotonState
    state_changed: Signal

    def __init__(self, machine: MachineSubsystem):
        super().__init__()
        self.machine = machine
        self.state = PhotonState()
        self.state_changed = Signal()

        _ = self.machine.on_connected.connect(self._handle_machine_connected)

    def _handle_machine_connected(self, sender):
        if not self.machine.gcodeio:
            log.warning("machine connected but GCodeIO unavailable?")
            return

        # TODO: Handle cleaning up any existing Photon object

        self._rs485 = RS485(self.machine.gcodeio)
        self._photon = Photon(self._rs485)
        self._photon_proxy = DeferredObjectProxy(target=self._photon, dispatcher=self._dispatcher)

        _ = self._photon.state_changed.connect(self._handle_photon_state_changed)
        self.update_state()

    def _handle_photon_state_changed(self, sender, state):
        _ = self.update_state()

    def update_state(self):
        if not self._photon:
            return
        self.state = self._photon.state
        _ = self.state_changed.send(self, state=self.state)

    @property
    def photon(self):
        if not self._photon_proxy:
            return None
        return cast(Photon, self._photon_proxy)

    @override
    def setup(self):
        self._dispatcher = SequentialDispatcher()
        self._dispatcher_thread = create_dispatcher_thread(self._dispatcher, name="photon-dispatcher")

    @override
    def start(self):
        self._dispatcher_thread.start()

    @override
    def stop(self):
        self._dispatcher_thread.stop()

    @property
    @override
    def started(self):
        return self._dispatcher_thread.is_alive

    @property
    @override
    def stopped(self):
        return self._dispatcher_thread.stopped

    @property
    @override
    def error(self):
        return self._dispatcher_thread.promise.error
