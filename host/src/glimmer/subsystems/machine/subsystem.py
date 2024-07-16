# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pydantic
from blinker import Signal

from glimmer.app.registry import REGISTRY
from glimmer.common import logging
from glimmer.subsystems import gcodeio

from .controller import AbstractController, ControllerState, LumenController

log = logging.bind(prefix="machine")


class MachineState(pydantic.BaseModel):
    connected: bool = False
    port: str | None = None
    controller: ControllerState | None = None


def _gcodeio():
    return REGISTRY.get(gcodeio.GCodeIOSubsystem)


class MachineSubsystem:
    controller: AbstractController | None = None

    state: MachineState
    state_changed: Signal
    on_connected: Signal

    def __init__(self):
        super().__init__()
        self.state = MachineState()
        self.state_changed = Signal()
        self.on_connected = Signal()

        _ = gcodeio.events.connected.connect(self._handle_gcodeio_connected)
        _ = gcodeio.events.disconnected.connect(receiver=self._handle_gcodeio_disconnected)

    @property
    def connected(self):
        return _gcodeio().connected

    @property
    def port(self) -> str | None:
        return _gcodeio().port

    def update_state(self):
        self.state.connected = self.connected
        self.state.port = self.port
        self.state.controller = self.controller.state if self.controller else None

        _ = self.state_changed.send(self, state=self.state)

        return self.state

    def _handle_gcodeio_connected(self, sender: gcodeio.GCodeIOSubsystem, *, port: str):
        gcodeio = sender.gcodeio
        i2cio = sender.i2cio
        if not gcodeio or not i2cio:
            return

        # TODO: What if we already have a controller object?
        self.controller = LumenController(gcodeio, i2cio)

        _ = self.controller.state_changed.connect(self._handle_controller_state_changed)
        firmware_info = self.controller.read_firmware_info()

        log.success("connected", firmware_info=firmware_info)
        _ = self.update_state()

    def _handle_gcodeio_disconnected(self, sender):
        _ = self.update_state()

    def _handle_controller_state_changed(self, sender, state):
        _ = self.update_state()


def setup_subsystem(context):
    from .rpc import MachineRPC

    subsystem = MachineSubsystem()
    context.register_subsystem(MachineSubsystem, subsystem)
    context.register_rpc(MachineRPC(subsystem))

    return subsystem
