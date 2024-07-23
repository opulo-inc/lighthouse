# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pydantic

from glimmer.app.registry import REGISTRY
from glimmer.common import logging
from glimmer.common.fura import IServiceContext
from glimmer.common.threading.promise import CancelledError
from glimmer.subsystems import gcodeio
from glimmer.subsystems.rpc.subsystem import RPCServerSubsystem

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

    def __init__(self, context: IServiceContext):
        super().__init__()
        self.context = context
        self.state = MotionState()

    def update_state(self):
        self.state.ready = _gcodeio().connected and self.controller is not None
        self.state.controller = self.controller.state if self.controller else None

        self.context.fire_event("motion.on_state_changed", self.state)
        return self.state

    def handle_gcodeio_connected(self, *, port: str):
        gcodeio = _gcodeio().gcodeio
        i2cio = _gcodeio().i2cio
        if not gcodeio or not i2cio:
            log.error("gcodeio.on_connected fired but no gcodeio is not available?")
            return

        # TODO: What if we already have a controller object?
        self.controller = LumenController(gcodeio, i2cio)

        _ = self.controller.on_state_changed.connect(receiver=self._handle_controller_state_changed)

        try:
            firmware_info = self.controller.read_firmware_info()
            log.success("connected", firmware_info=firmware_info)

        except (TimeoutError, CancelledError) as exc:
            log.error("failed to read firmware info", exc=exc)
            # TODO: disconnect??

        _ = self.update_state()

    def handle_gcodeio_disconnected(self):
        log.info("disconnected")
        _ = self.update_state()

    def _handle_controller_state_changed(self, sender, state):
        _ = self.update_state()

    def ensure_controller(self):
        # TODO: Figure out how best to communicate this to the RPC client
        if self.controller is None:
            msg = "Not connected or controller not available"
            raise RuntimeError(msg)
        return self.controller


def setup_subsystem(context: IServiceContext):
    from glimmer.app.registry import REGISTRY

    from .rpc import MotionRPC

    subsystem = MotionSubsystem(context)

    context.listen("gcodeio.on_connected", subsystem.handle_gcodeio_connected)
    context.listen("gcodeio.on_disconnected", subsystem.handle_gcodeio_disconnected)

    context.register_command("motion.get_state", subsystem.update_state)
    context.register_command("motion.read_firmware_info", lambda: subsystem.ensure_controller().read_firmware_info())
    context.register_command("motion.read_debug_info", lambda: subsystem.ensure_controller().read_debug_info())
    context.register_command("motion.home", lambda *axes: subsystem.ensure_controller().home(*axes))
    context.register_command("motion.move", lambda **axes: subsystem.ensure_controller().move(**axes))
    context.register_command("motion.finish_moves", lambda: subsystem.ensure_controller().finish_moves())
    context.register_command("motion.read_position", lambda: subsystem.ensure_controller().read_position())
    context.register_command("motion.enable_movement", lambda: subsystem.ensure_controller().enable_movement())
    context.register_command("motion.disable_movement", lambda: subsystem.ensure_controller().disable_movement())
    context.register_command(
        "motion.set_light", lambda which, color: subsystem.ensure_controller().set_light(which, color)
    )
    context.register_command("motion.enable_pump", lambda which: subsystem.ensure_controller().enable_pump(which))
    context.register_command("motion.disable_pump", lambda which: subsystem.ensure_controller().disable_pump(which))
    context.register_command("motion.enable_valve", lambda which: subsystem.ensure_controller().enable_valve(which))
    context.register_command("motion.disable_valve", lambda which: subsystem.ensure_controller().disable_valve(which))
    context.register_command("motion.read_pressure", lambda which: subsystem.ensure_controller().read_pressure(which))

    # TODO: This should change once I figure out how RPCs should work.
    REGISTRY.get(RPCServerSubsystem).register(MotionRPC(context))

    return subsystem
