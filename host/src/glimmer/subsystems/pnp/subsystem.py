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

from ._pnp import PickAndPlace
from ._types import Coordinate, IPickAndPlaceActions

log = logging.bind(prefix="pnp")


def setup_subsystem(context: IServiceContext):
    actions = ActionsOverFura(context.execute_command)
    pnp = PickAndPlace(actions=actions)
    svc = PickAndPlaceService(pnp)

    context.register_command("pnp.uncalibrated_move", svc.uncalibrated_move)
    context.register_command("pnp.move", svc.move)
    context.register_command("pnp.move_nozzle", svc.move_nozzle)
    context.register_command("pnp.move_nozzle_z", svc.move_nozzle_z)
    context.register_command("pnp.rotate_nozzle", svc.rotate_nozzle)
    context.register_command("pnp.home", svc.home)
    context.register_command("pnp.calibrate_xy", svc.calibrate_xy)
    context.register_command("pnp.pick", svc.pick)
    context.register_command("pnp.place", svc.place)
    context.register_command("pnp.discard", svc.discard)

    context.listen("machineio.on_connected", svc.handle_machineio_connected)
    context.listen("machineio.on_disconnected", svc.handle_machineio_disconnected)

    log.success("service created", config=pnp.config)


class PickAndPlaceService:
    """Thin wrapper over PickAndPlace to make it callable from Fura commands"""

    def __init__(self, pnp: PickAndPlace):
        self.pnp = pnp
        super().__init__()

    def handle_machineio_connected(self, *, port: str):
        self.pnp.handle_machine_connected()

    def handle_machineio_disconnected(self):
        self.pnp.handle_machine_disconnected()

    def uncalibrated_move(self, *, x: Coordinate, y: Coordinate, safe_z: bool = True):
        return self.pnp.uncalibrated_move(x, y, safe_z=safe_z).unwrap()

    def move(self, *, x: Coordinate, y: Coordinate, safe_z: bool = True):
        return self.pnp.move(x, y, safe_z=safe_z).unwrap()

    def move_nozzle(self, *, nozzle: str, x: Coordinate, y: Coordinate, safe_z: bool = True):
        return self.pnp.move_nozzle(nozzle, x, y, safe_z=safe_z).unwrap()

    def move_nozzle_z(self, *, nozzle: str, z: Coordinate):
        return self.pnp.move_nozzle_z(nozzle, z).unwrap()

    def rotate_nozzle(self, *, nozzle: str, angle: Angle):
        return self.pnp.rotate_nozzle(nozzle, angle).unwrap()

    def home(self):
        return self.pnp.home().unwrap()

    def calibrate_xy(self):
        return self.pnp.calibrate_xy().unwrap()

    def pick(self, *, nozzle: str, x: Coordinate, y: Coordinate, z: Coordinate):
        return self.pnp.pick(nozzle, x, y, z).unwrap()

    def place(self, *, nozzle: str, x: Coordinate, y: Coordinate, z: Coordinate, rotation: Angle):
        return self.pnp.place(nozzle, x, y, z, rotation).unwrap()

    def discard(self, *, nozzle: str):
        return self.pnp.discard(nozzle).unwrap()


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
    def move_safe_z(self) -> None:
        self._execute_command("motion.safe_z").result()

    @override
    def move_xy(self, x: Decimal, y: Decimal) -> None:
        self._execute_command("motion.move", axes=dict(x=x, y=y)).result()

    @override
    def move_nozzle_z(self, nozzle: str, z: Decimal) -> None:
        axis = dict(left="z1", right="z2")[nozzle]
        self._execute_command("motion.move", axes={axis: z}).result()

    @override
    def rotate_nozzle(self, nozzle: str, angle: Angle) -> None:
        axis = dict(left="a", right="b")[nozzle]
        self._execute_command("motion.move", axes={axis: angle.degrees}).result()

    @override
    def home_xy(self) -> None:
        self._execute_command("motion.home", "x", "y").result()

    @override
    def home_z(self) -> None:
        self._execute_command("motion.home", "z").result()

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
