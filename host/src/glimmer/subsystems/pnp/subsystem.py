# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Callable
from typing import override

from glimmer.common import logging
from glimmer.common.fura import IWorkerContext
from glimmer.common.math.angle import Angle
from glimmer.common.result import unwrapped
from glimmer.common.threading import Promise

from ._pnp import PickAndPlace
from ._types import IPickAndPlaceIO

log = logging.bind(prefix="pnp")


def setup_subsystem(context: IWorkerContext):
    io = FuraPickAndPlaceIO(context.execute_command)
    pnp = PickAndPlace(io=io)

    context.register_command("pnp.get_state", lambda: pnp.state())
    context.register_command("pnp.uncalibrated_move", unwrapped(pnp.uncalibrated_move))
    context.register_command("pnp.move", unwrapped(pnp.move))
    context.register_command("pnp.move_nozzle", unwrapped(pnp.move_nozzle))
    context.register_command("pnp.move_nozzle_z", unwrapped(pnp.move_nozzle_z))
    context.register_command("pnp.rotate_nozzle", unwrapped(pnp.rotate_nozzle))
    context.register_command("pnp.home", unwrapped(pnp.home))
    context.register_command("pnp.calibrate_xy", unwrapped(pnp.calibrate_xy))
    context.register_command("pnp.pick", unwrapped(pnp.pick))
    context.register_command("pnp.place", unwrapped(pnp.place))
    context.register_command("pnp.discard", unwrapped(pnp.discard))

    context.listen("machineio.on_connected", lambda *_, **__: pnp.handle_machine_connected())
    context.listen("machineio.on_disconnected", lambda *_, **__: pnp.handle_machine_disconnected())

    pnp.on_state_changed(lambda state: context.fire_event("pnp.on_state_changed", state))

    log.success("setup", config=pnp.config)


class FuraPickAndPlaceIO(IPickAndPlaceIO):
    def __init__(self, execute_command: Callable[..., Promise]):
        super().__init__()
        self._execute_command = execute_command

    @override
    def apply_velocity_and_acceleration(self, velocity: float, acceleration: float) -> None:
        # TODO: Actually apply velocity and acceleration.
        pass

    @override
    def finish_moves(self) -> None:
        self._execute_command("motion.finish_moves").result()

    @override
    def move_safe_z(self) -> None:
        self._execute_command("motion.safe_z").result()

    @override
    def move_xy(self, x: float, y: float) -> None:
        self._execute_command("motion.move", axes=dict(x=x, y=y)).result()

    @override
    def move_nozzle_z(self, nozzle: str, z: float) -> None:
        axis = f"z_{nozzle}"
        self._execute_command("motion.move", axes={axis: z}).result()

    @override
    def rotate_nozzle(self, nozzle: str, angle: Angle) -> None:
        axis = f"r_{nozzle}"
        self._execute_command("motion.move", axes={axis: angle.degrees}).result()

    @override
    def home_xy(self) -> None:
        self._execute_command("motion.home", axes=["x", "y"]).result()

    @override
    def home_z(self) -> None:
        self._execute_command("motion.home", axes=["z"]).result()

    @override
    def enable_vacuum(self, nozzle: str) -> None:
        self._execute_command("motion.enable_pump", nozzle).result()
        self._execute_command("motion.enable_valve", nozzle).result()

    @override
    def disable_vacuum(self, nozzle: str) -> None:
        self._execute_command("motion.disable_pump", nozzle).result()
        self._execute_command("motion.disable_valve", nozzle).result()

    @override
    def get_top_camera_snapshot(self) -> bytes:
        return self._execute_command("cameraio.get_snapshot", camera="top").result()
