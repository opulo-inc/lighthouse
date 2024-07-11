# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import cast, override

import pydantic
from blinker import Signal

from glimmer.base import logging
from glimmer.base.subsystem import AbstractSubsystem
from glimmer.base.threading.deferred import DeferredObjectProxy, SequentialDispatcher
from glimmer.base.threading.looping import LoopingThread
from glimmer.base.threading.promise import Promise
from glimmer.machine import serialio
from glimmer.machine.controller import AbstractController, ControllerState, LumenController
from glimmer.machine.gcodeio import GCodeIO
from glimmer.machine.photon.photon import Photon
from glimmer.machine.rs485 import RS485, AbstractRS485

log = logging.bind(prefix="machine")


class MachineState(pydantic.BaseModel):
    connected: bool = False
    port: str | None = None
    controller: ControllerState | None = None


class MachineSubsystem(AbstractSubsystem):
    _dispatcher: SequentialDispatcher
    _dispatcher_thread: LoopingThread
    _serial: serialio.AbstractSerialTextIO | None = None
    _session: GCodeIO | None = None
    _controller: AbstractController | None = None
    _controller_proxy: DeferredObjectProxy | None = None
    _rs485: AbstractRS485 | None = None
    _photon: Photon | None = None
    _photon_proxy: DeferredObjectProxy | None = None

    state: MachineState
    state_changed: Signal

    def __init__(self):
        super().__init__()
        self.state_changed = Signal()
        self.state = MachineState()

    @property
    def connected(self):
        return self._session is not None and not self._session.stopped

    @property
    def port(self) -> str | None:
        return self._serial and self._serial.name

    @property
    def controller(self) -> AbstractController:
        assert self._controller_proxy is not None
        return cast(AbstractController, self._controller_proxy)

    @property
    def photon(self) -> Photon:
        assert self._photon_proxy is not None
        return cast(Photon, self._photon_proxy)

    def update_state(self):
        self.state.connected = self.connected
        self.state.port = self.port

        if self.connected and self._controller:
            self.state.controller = self._controller.state
        else:
            self.state.controller = None

        _ = self.state_changed.send(self, state=self.state)

        return self.state

    def _handle_controller_state_changed(self, sender, state):
        _ = self.update_state()

    @override
    def setup(self):
        self._dispatcher = SequentialDispatcher()
        self._dispatcher_thread = LoopingThread(self._dispatcher.dispatch_one, name="machine-dispacher")

    @override
    def start(self):
        self._dispatcher_thread.start()

    @override
    def stop(self):
        self._dispatcher_thread.stop()
        if self._session:
            self._session.stop()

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

    def connect(
        self,
        *,
        port_name: str,
    ) -> Promise:
        return self._dispatcher.defer(self._connect, port_name)

    def _connect(self, port_name: str):
        # Note: locking is not needed here, since SequentialDispatcher ensures
        # that this is never called concurrently.
        if self.connected:
            assert self._session is not None

            if self._session.io.name == port_name:
                logging.info(f"already connected to {port_name}, doing nothing")
                return

            msg = "already connected!"
            raise ValueError(msg)

        log.info(f"connecting to {port_name}...")

        self._serial = serialio.open(port_name)
        self._session = GCodeIO(self._serial)
        self._session.start()
        self._controller = LumenController(self._session)
        self._rs485 = RS485(self._session)
        self._photon = Photon(self._rs485)

        self._controller_proxy = DeferredObjectProxy(target=self._controller, dispatcher=self._dispatcher)
        self._photon_proxy = DeferredObjectProxy(target=self._photon, dispatcher=self._dispatcher)

        _ = self._controller.state_changed.connect(self._handle_controller_state_changed)

        _ = self._controller.read_firmware_info()

        log.success("connected")

        _ = self.update_state()
