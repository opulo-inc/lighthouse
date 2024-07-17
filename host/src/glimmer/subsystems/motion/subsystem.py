# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pydantic
from blinker import Signal

from glimmer.app.registry import REGISTRY
from glimmer.common import logging
from glimmer.subsystems import gcodeio

from ._lumen_controller import LumenController
from .controller import AbstractMotionController, MotionControllerState

log = logging.bind(prefix="motion")


class MotionState(pydantic.BaseModel):
    ready: bool = False
    controller: MotionControllerState | None = None


def _gcodeio():
    return REGISTRY.get(gcodeio.GCodeIOSubsystem)


class MotionSubsystem:
    controller: AbstractMotionController | None = None

    state: MotionState
    on_state_changed: Signal

    def __init__(self):
        super().__init__()
        self.state = MotionState()
        self.on_state_changed = Signal()

        _ = gcodeio.events.on_connected.connect(self._handle_gcodeio_connected)
        _ = gcodeio.events.on_disconnected.connect(receiver=self._handle_gcodeio_disconnected)

    def update_state(self):
        self.state.ready = _gcodeio().connected and self.controller is not None
        self.state.controller = self.controller.state if self.controller else None

        _ = self.on_state_changed.send(self, state=self.state)

        return self.state

    def _handle_gcodeio_connected(self, sender: gcodeio.GCodeIOSubsystem, *, port: str):
        gcodeio = sender.gcodeio
        i2cio = sender.i2cio
        if not gcodeio or not i2cio:
            return

        # TODO: What if we already have a controller object?
        self.controller = LumenController(gcodeio, i2cio)

        _ = self.controller.on_state_changed.connect(receiver=self._handle_controller_state_changed)
        firmware_info = self.controller.read_firmware_info()

        log.success("connected", firmware_info=firmware_info)
        _ = self.update_state()

    def _handle_gcodeio_disconnected(self, sender):
        _ = self.update_state()

    def _handle_controller_state_changed(self, sender, state):
        _ = self.update_state()


def setup_subsystem(context):
    from .rpc import MotionRPC

    subsystem = MotionSubsystem()
    context.register_subsystem(MotionSubsystem, subsystem)
    context.register_rpc(MotionRPC(subsystem))

    return subsystem
