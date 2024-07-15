# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import cast, override

import pydantic
from blinker import Signal

from glimmer.app.registry import REGISTRY
from glimmer.common import logging
from glimmer.common.subsystem import AbstractSubsystem
from glimmer.common.threading.deferred import DeferredObjectProxy, SequentialDispatcher, create_dispatcher_thread
from glimmer.common.threading.looping import LoopingThread
from glimmer.common.threading.promise import Promise
from glimmer.machine.controller import AbstractController, ControllerState, LumenController
from glimmer.machine.gcodeio import GCodeIO
from glimmer.services.gcodeio import GCodeIOSubsystem

log = logging.bind(prefix="machine")


class MachineState(pydantic.BaseModel):
    connected: bool = False
    port: str | None = None
    controller: ControllerState | None = None


def _gcodeio():
    return REGISTRY.get(GCodeIOSubsystem)


class MachineSubsystem(AbstractSubsystem):
    _dispatcher: SequentialDispatcher
    _dispatcher_thread: LoopingThread
    _controller: AbstractController | None = None
    _controller_proxy: DeferredObjectProxy | None = None

    state: MachineState
    state_changed: Signal
    on_connected: Signal

    def __init__(self):
        super().__init__()
        self.state = MachineState()
        self.state_changed = Signal()
        self.on_connected = Signal()

    @property
    def connected(self):
        return _gcodeio().connected

    @property
    def port(self) -> str | None:
        return _gcodeio().port

    @property
    def gcodeio(self) -> GCodeIO | None:
        return _gcodeio().gcodeio

    @property
    def controller(self) -> AbstractController:
        assert self._controller_proxy is not None
        return cast(AbstractController, self._controller_proxy)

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
        self._dispatcher_thread = create_dispatcher_thread(self._dispatcher, name="machine-dispatcher")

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

    def connect(
        self,
        *,
        port_name: str,
    ) -> Promise:
        return self._dispatcher.defer(self._connect, port_name)

    def _connect(self, port_name: str):
        # Note: locking is not needed here, since SequentialDispatcher ensures
        # that this is never called concurrently.

        gcodeio = _gcodeio()

        gcodeio.connect(port_name=port_name)

        if not gcodeio.connected or not gcodeio.gcodeio:
            return

        self._controller = LumenController(gcodeio.gcodeio)
        self._controller_proxy = DeferredObjectProxy(target=self._controller, dispatcher=self._dispatcher)

        _ = self._controller.state_changed.connect(self._handle_controller_state_changed)
        _ = self._controller.read_firmware_info()

        log.success("connected")

        _ = self.update_state()
        _ = self.on_connected.send()
