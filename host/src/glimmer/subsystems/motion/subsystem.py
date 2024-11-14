# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pydantic

from glimmer.common import logging
from glimmer.common.event_value import EventValue
from glimmer.common.events import Emitter
from glimmer.common.fura import IWorkerContext
from glimmer.common.threading.promise import CancelledError
from glimmer.subsystems.machineio import IMachineIO
from glimmer.subsystems.machineio.types.gcodeio import IGCodeIO
from glimmer.subsystems.machineio.types.i2cio import II2CIO

from ._lumen_controller import LumenController
from .controller import AbstractMotionController, MotionControllerState

log = logging.bind(prefix="motion")


class MotionState(pydantic.BaseModel):
    ready: bool = False
    controller: MotionControllerState


class MotionSubsystem:
    controller: AbstractMotionController

    def __init__(self, gcodeio: IGCodeIO, i2cio: II2CIO):
        super().__init__()
        self.gcodeio = gcodeio
        self.i2cio = i2cio

        self._state = EventValue(MotionState(controller=MotionControllerState()))
        self.on_state_changed = self._state.on_changed
        self.controller = LumenController(self.gcodeio, self.i2cio)
        self.controller.on_state_changed(self._handle_controller_state_changed)

        self.gcodeio.on_connected(self.handle_machineio_connected)
        self.gcodeio.on_disconnected(self.handle_machineio_disconnected)

    def get_state(self):
        return self._state.get()

    def update_state(self):
        self._state.set(
            MotionState(
                ready=self.gcodeio.is_connected(),
                controller=self.controller.state,
            )
        )

    def _handle_controller_state_changed(self, state: MotionControllerState):
        _ = self.update_state()

    def handle_machineio_connected(self, port: str):
        try:
            firmware_info = self.controller.read_firmware_info()
            log.success("connected", firmware_info=logging.shorten(firmware_info))

        except (TimeoutError, CancelledError) as exc:
            log.error("failed to read firmware info", exc=exc)
            # TODO: disconnect??

        try:
            self.controller.reset()
        except (TimeoutError, CancelledError) as exc:
            log.error("failed while resetting controller state", exc=exc)
            # TODO: disconnect??

        _ = self.update_state()

    def handle_machineio_disconnected(self, error):
        log.info("disconnected")
        _ = self.update_state()


def setup_subsystem(context: IWorkerContext, machineio: IMachineIO):
    subsystem = MotionSubsystem(machineio.gcodeio(), machineio.i2cio())

    subsystem.on_state_changed(lambda state: context.fire_event("motion.on_state_changed", state))

    context.register_command("motion.get_state", subsystem.update_state)
    context.register_command("motion.read_firmware_info", subsystem.controller.read_firmware_info)
    context.register_command("motion.read_debug_info", subsystem.controller.read_debug_info)
    context.register_command("motion.home", subsystem.controller.home)
    context.register_command("motion.move", subsystem.controller.move)
    context.register_command("motion.safe_z", subsystem.controller.safe_z)
    context.register_command("motion.finish_moves", subsystem.controller.finish_moves)
    context.register_command("motion.read_position", subsystem.controller.read_position)
    context.register_command("motion.enable_movement", subsystem.controller.enable_movement)
    context.register_command("motion.disable_movement", subsystem.controller.disable_movement)
    context.register_command("motion.set_light", subsystem.controller.set_light)
    context.register_command("motion.enable_pump", subsystem.controller.enable_pump)
    context.register_command("motion.disable_pump", subsystem.controller.disable_pump)
    context.register_command("motion.enable_valve", subsystem.controller.enable_valve)
    context.register_command("motion.disable_valve", subsystem.controller.disable_valve)
    context.register_command("motion.read_pressure", subsystem.controller.read_pressure)
