# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Callable
from decimal import Decimal
from typing import override

from glimmer.common import logging
from glimmer.common.fura import IServiceContext
from glimmer.common.math.angle import Angle
from glimmer.common.threading import Promise

from ._pnp import Coordinate, IPickAndPlaceActions, PickAndPlace

log = logging.bind(prefix="pnp")


def setup_subsystem(context: IServiceContext):
    pnp_svc = PickAndPlaceService(context)

    context.register_command("pnp.uncalibrated_move", pnp_svc.uncalibrated_move)
    context.register_command("pnp.move", pnp_svc.move)
    context.register_command("pnp.move_nozzle", pnp_svc.move_nozzle)
    context.register_command("pnp.move_nozzle_z", pnp_svc.move_nozzle_z)
    context.register_command("pnp.rotate_nozzle", pnp_svc.rotate_nozzle)
    context.register_command("pnp.home", pnp_svc.home)
    context.register_command("pnp.calibrate_xy", pnp_svc.calibrate_xy)
    context.register_command("pnp.pick", pnp_svc.pick)
    context.register_command("pnp.place", pnp_svc.place)
    context.register_command("pnp.discard", pnp_svc.discard)

    context.listen("machineio.on_connected", pnp_svc.handle_machineio_connected)
    context.listen("machineio.on_disconnected", pnp_svc.handle_machineio_disconnected)

    log.success("service created", config=pnp_svc.pnp.config)


class PickAndPlaceService:
    def __init__(self, context: IServiceContext):
        super().__init__()
        self.context = context
        self.actions = ActionsOverFura(context.execute_command)
        self.pnp = PickAndPlace(actions=self.actions)

    def handle_machineio_connected(self, *, port: str):
        self.pnp.handle_machine_connected()

    def handle_machineio_disconnected(self):
        self.pnp.handle_machine_disconnected()

    def uncalibrated_move(self, *, x: Coordinate, y: Coordinate, safe_z: bool = True):
        return self.pnp.uncalibrated_move(x, y, safe_z=safe_z).unwrap()

    def move(self, *, x: Coordinate, y: Coordinate, safe_z: bool = True):
        return self.pnp.move(x, y, safe_z=safe_z).unwrap()

    def move_nozzle(self, *, nozzle: int, x: Coordinate, y: Coordinate, safe_z: bool = True):
        return self.pnp.move_nozzle(nozzle, x, y, safe_z=safe_z).unwrap()

    def move_nozzle_z(self, *, nozzle: int, z: Coordinate):
        return self.pnp.move_nozzle_z(nozzle, z).unwrap()

    def rotate_nozzle(self, *, nozzle: int, angle: Angle):
        return self.pnp.rotate_nozzle(nozzle, angle).unwrap()

    def home(self):
        return self.pnp.home().unwrap()

    def calibrate_xy(self):
        return self.pnp.calibrate_xy().unwrap()

    def pick(self, *, nozzle: int, x: Coordinate, y: Coordinate, z: Coordinate):
        return self.pnp.pick(nozzle, x, y, z).unwrap()

    def place(self, *, nozzle: int, x: Coordinate, y: Coordinate, z: Coordinate, rotation: Angle):
        return self.pnp.place(nozzle, z, y, z, rotation).unwrap()

    def discard(self, *, nozzle: int):
        return self.pnp.discard(nozzle).unwrap()


# TODO: If the calls to execute_command returned Result, handling errors would be
# a bit easier. It may make sense to have the motion subsystem return Result() from
# calls, but we'd need to modify the Fura <-> RPC bridge to support serializing Result
# types.


class ActionsOverFura(IPickAndPlaceActions):
    def __init__(self, execute_command: Callable[..., Promise]):
        super().__init__()
        self._execute_command = execute_command

    @override
    def apply_velocity_and_acceleration(self, velocity: Decimal, acceleration: Decimal) -> None:
        # TODO: Actually apply velocity and acceleration.
        pass

    @override
    def finish_moves(self) -> None:
        self._execute_command("motion.finish_moves").result()

    @override
    def move_safe_z(self, safe_z: Decimal) -> None:
        self._execute_command("motion.move", axes=dict(z=safe_z)).result()

    @override
    def move_xy(self, x: Decimal, y: Decimal) -> None:
        self._execute_command("motion.move", axes=dict(x=x, y=y)).result()

    @override
    def move_nozzle_z(self, nozzle: int, z: Decimal) -> None:
        # TODO: Pass nozzle into motion.move!
        self._execute_command("motion.move", axes=dict(z=z)).result()

    @override
    def rotate_nozzle(self, nozzle: int, angle: Angle) -> None:
        axes = {}
        if nozzle == 0:
            axes = dict(a=angle.degrees)
        elif nozzle == 1:
            axes = dict(b=angle.degrees)

        self._execute_command("motion.move", axes=axes).result()

    @override
    def home_xy(self) -> None:
        self._execute_command("motion.home", "x", "y").result()

    @override
    def home_z(self) -> None:
        self._execute_command("motion.home", "z").result()

    @override
    def enable_vacuum(self, nozzle: int) -> None:
        self._execute_command("motion.enable_pump", nozzle).result()
        self._execute_command("motion.enable_valve", nozzle).result()

    @override
    def disable_vacuum(self, nozzle: int) -> None:
        self._execute_command("motion.disable_pump", nozzle).result()
        self._execute_command("motion.disable_valve", nozzle).result()

    @override
    def get_top_camera_snapshot(self) -> bytes:
        return self._execute_command("cameraio.get_snapshot", camera="top").result()
