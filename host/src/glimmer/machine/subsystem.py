# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pydantic
from blinker import Signal

from glimmer.app.registry import REGISTRY
from glimmer.common import logging
from glimmer.common.subsystem import SimpleSubsystem
from glimmer.machine.controller import AbstractController, ControllerState, LumenController
from glimmer.machine.gcodeio import GCodeIO
from glimmer.services.dispatcher import DispatcherSubsystem
from glimmer.services.gcodeio import GCodeIOSubsystem
from glimmer.services.gcodeio import events as gcodeio_events

log = logging.bind(prefix="machine")


class MachineState(pydantic.BaseModel):
    connected: bool = False
    port: str | None = None
    controller: ControllerState | None = None


def _gcodeio():
    return REGISTRY.get(GCodeIOSubsystem)


class MachineSubsystem(SimpleSubsystem):
    _real_controller: AbstractController | None = None
    _controller_proxy: AbstractController | None = None

    state: MachineState
    state_changed: Signal
    on_connected: Signal

    def __init__(self):
        super().__init__()
        self.state = MachineState()
        self.state_changed = Signal()
        self.on_connected = Signal()

        _ = gcodeio_events.connected.connect(self._handle_gcodeio_connected)
        _ = gcodeio_events.disconnected.connect(receiver=self._handle_gcodeio_disconnected)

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
    def controller(self) -> AbstractController | None:
        return self._controller_proxy

    def update_state(self):
        self.state.connected = self.connected
        self.state.port = self.port

        if self.connected and self._real_controller:
            self.state.controller = self._real_controller.state
        else:
            self.state.controller = None

        _ = self.state_changed.send(self, state=self.state)

        return self.state

    def _handle_gcodeio_connected(self, sender: GCodeIOSubsystem, *, port: str):
        io = sender.gcodeio
        if not io:
            return

        # TODO: What if we already have a controller object?
        # TODO: Re-evaluate if we even need to use the dispatcher in this layer
        dispatcher = REGISTRY.get(DispatcherSubsystem)
        self._real_controller = LumenController(io)
        self._controller_proxy = dispatcher.proxy(self._real_controller)

        _ = self._real_controller.state_changed.connect(self._handle_controller_state_changed)
        firmware_info = self._real_controller.read_firmware_info()

        log.success("connected", firmware_info=firmware_info)
        _ = self.update_state()

    def _handle_gcodeio_disconnected(self):
        _ = self.update_state()

    def _handle_controller_state_changed(self, sender, state):
        _ = self.update_state()
