# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Callable
from typing import override

from glimmer.common import logging
from glimmer.common.fura import IWorkerContext
from glimmer.common.math.angle import Angle
from glimmer.common.threading import Promise

from .pnp import PickAndPlace
from .types import ICameraIO, IMachineIO

log = logging.bind(prefix="pnp")


def setup_subsystem(context: IWorkerContext):
    machineio = FuraMachineIO(context.execute_command)
    cameraio = FuraCameraIO(context.execute_command)
    pnp = PickAndPlace(machineio=machineio, cameraio=cameraio)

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

    pnp.on_state_changed(lambda state: context.fire_event("pnp.on_state_changed", state))

    log.success("setup", config=pnp.config)


class FuraMachineIO(IMachineIO):
    def __init__(self, execute_command: Callable[..., Promise]):
        super().__init__()
        self._execute_command = execute_command

    @override
    def set_movement_speed(self, velocity_mm_s: float, acceleration_mm_s2: float) -> None:
        self._execute_command(
            "motion.set_movement_speed",
            velocity_mm_s=velocity_mm_s,
            acceleration_mm_s2=acceleration_mm_s2,
        )

    @override
    def home_xy(self) -> None:
        self._execute_command("motion.home", axes=["x", "y"]).result()

    @override
    def home_z(self) -> None:
        self._execute_command("motion.home", axes=["z"]).result()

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
    def move_nozzle_r(self, nozzle: str, angle: Angle) -> None:
        axis = f"r_{nozzle}"
        self._execute_command("motion.move", axes={axis: angle.degrees}).result()

    @override
    def finish_moves(self) -> None:
        self._execute_command("motion.finish_moves").result()

    @override
    def enable_vacuum(self, nozzle: str) -> None:
        self._execute_command("motion.enable_pump", nozzle).result()
        self._execute_command("motion.enable_valve", nozzle).result()

    @override
    def disable_vacuum(self, nozzle: str) -> None:
        self._execute_command("motion.disable_pump", nozzle).result()
        self._execute_command("motion.disable_valve", nozzle).result()

    @override
    def read_pressure(self, nozzle: str) -> float:
        return self._execute_command("motion.read_pressure", nozzle).result()


class FuraCameraIO(ICameraIO):
    def __init__(self, execute_command: Callable[..., Promise]):
        super().__init__()
        self._execute_command = execute_command

    @override
    def get_top_camera_snapshot(self) -> bytes:
        return self._execute_command("cameraio.get_snapshot", camera="top").result()
