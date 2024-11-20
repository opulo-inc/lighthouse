# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Callable
from typing import override

from glimmer.common.fura import IWorkerContext
from glimmer.common.threading import Promise
from glimmer.machineio.motion_controller import IMotionController
from glimmer.pnp import ICameraIO, PickAndPlace


def setup(context: IWorkerContext, motion: IMotionController):
    cameraio = FuraCameraIOAdapter(context.execute_command)
    pnp = PickAndPlace(motion=motion, cameraio=cameraio)

    pnp.on_state_changed(lambda state: context.fire_event("pnp.on_state_changed", state))
    context.register_command("pnp.get_state", lambda: pnp.state())
    context.register_command("pnp.uncalibrated_move", pnp.uncalibrated_move)
    context.register_command("pnp.move", pnp.move)
    context.register_command("pnp.move_nozzle", pnp.move_nozzle)
    context.register_command("pnp.move_nozzle_z", pnp.move_nozzle_z)
    context.register_command("pnp.rotate_nozzle", pnp.rotate_nozzle)
    context.register_command("pnp.home", pnp.home)
    context.register_command("pnp.calibrate_xy", pnp.calibrate_xy)
    context.register_command("pnp.pick", pnp.pick)
    context.register_command("pnp.place", pnp.place)
    context.register_command("pnp.discard", pnp.discard)
    context.listen("gcodeio.on_connected", lambda *_, **__: pnp.handle_machine_connected())
    context.listen("gcodeio.on_disconnected", lambda *_, **__: pnp.handle_machine_disconnected())


class FuraCameraIOAdapter(ICameraIO):
    def __init__(self, execute_command: Callable[..., Promise]):
        super().__init__()
        self._execute_command = execute_command

    @override
    def get_top_camera_snapshot(self) -> bytes:
        return self._execute_command("cameraio.get_snapshot", camera="top").result()
