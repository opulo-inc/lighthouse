# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Callable
from decimal import Decimal
from typing import override

from glimmer.common import logging
from glimmer.common.fura import IServiceContext
from glimmer.common.math import Vec2D, Vec3D
from glimmer.common.math.angle import Angle
from glimmer.common.result import Err, Ok, Result
from glimmer.common.threading import Promise
from glimmer.subsystems.pnp._pneumatics import IPneumatics, PneumaticsError
from glimmer.subsystems.pnp._pnp import PickAndPlace

from . import _calibrate, _measure, _move

log = logging.bind(prefix="pnp")


def setup_subsystem(context: IServiceContext):
    pnp_svc = PickAndPlaceService(context)

    context.register_command("pnp.move", pnp_svc.move)
    context.register_command("pnp.move_camera", pnp_svc.move_camera)
    context.register_command("pnp.move_nozzle", pnp_svc.move_nozzle)
    context.register_command("pnp.rotate_nozzle", pnp_svc.rotate_nozzle)
    context.register_command("pnp.calibrate_home", pnp_svc.calibrate_home)
    context.register_command("pnp.calibrate_xy", pnp_svc.calibrate_xy)
    context.register_command("pnp.pick", pnp_svc.pick)
    context.register_command("pnp.place", pnp_svc.place)
    context.register_command("pnp.discard", pnp_svc.discard)

    context.listen("machineio.on_connected", pnp_svc.handle_machineio_connected)
    context.listen("machineio.on_disconnected", pnp_svc.handle_machineio_disconnected)

    log.success("service created", pnp_config=pnp_svc.pnp.config, mover_config=pnp_svc.mover.config)


class PickAndPlaceService:
    def __init__(self, context: IServiceContext):
        super().__init__()
        self.context = context
        self.mover = _move.Mover(
            actions=MoveActions(self.context.execute_command),
            config=_move.MoverConfig(),
        )
        self.pneumatics = Pneumatics(self.context.execute_command)
        self.measurer = _measure.Measurer(
            actions=MeasureActions(self.context.execute_command),
        )
        self.calibrator = _calibrate.Calibrator(
            mover=self.mover,
            measurer=self.measurer,
        )
        self.pnp = PickAndPlace(
            mover=self.mover,
            pneumatics=self.pneumatics,
            measurer=self.measurer,
            calibrator=self.calibrator,
        )

    def handle_machineio_connected(self, *, port: str):
        self.pnp.handle_machine_connected()

    def handle_machineio_disconnected(self):
        self.pnp.handle_machine_disconnected()

    def move(self, *, destination: Vec3D, safe_z: bool = True):
        return self.pnp.move(destination, safe_z=safe_z).unwrap()

    def move_camera(self, *, destination: Vec2D):
        return self.pnp.move_camera(destination).unwrap()

    def move_nozzle(self, *, nozzle: int, destination: Vec3D, safe_z: bool = True):
        return self.pnp.move_nozzle(nozzle, destination, safe_z=safe_z).unwrap()

    def rotate_nozzle(self, *, nozzle: int, angle: Angle):
        return self.pnp.rotate_nozzle(nozzle, angle).unwrap()

    def calibrate_home(self):
        return self.pnp.calibrate_home().unwrap()

    def calibrate_xy(self):
        return self.pnp.calibrate_xy().unwrap()

    def pick(self, *, nozzle: int, location: Vec3D):
        return self.pnp.pick(nozzle, location).unwrap()

    def place(self, *, nozzle: int, location: Vec3D, rotation: Angle):
        return self.pnp.place(nozzle, location, rotation).unwrap()

    def discard(self, *, nozzle: int):
        return self.pnp.discard(nozzle).unwrap()


class MoveActions(_move.IMoverActions):
    def __init__(self, execute_command: Callable[..., Promise]):
        super().__init__()
        self._execute_command = execute_command

    @override
    def apply_velocity_and_acceleration(self, velocity: Decimal, acceleration: Decimal) -> None:
        # TODO: Actually apply velocity and acceleration.
        pass

    @override
    def move_to_safe_z(self, safe_z: Decimal) -> None:
        self._execute_command("motion.move", axes=dict(z=safe_z)).result()

    @override
    def move_to_xy(self, x: Decimal, y: Decimal) -> None:
        self._execute_command("motion.move", axes=dict(x=x, y=y)).result()

    @override
    def move_to_z(self, z: Decimal) -> None:
        self._execute_command("motion.move", axes=dict(z=z)).result()

    @override
    def move_to_xyz(self, x: Decimal, y: Decimal, z: Decimal) -> None:
        self._execute_command("motion.move", axes=dict(x=x, y=y, z=z)).result()

    @override
    def rotate_to_a(self, angle: Angle) -> None:
        self._execute_command("motion.move", axes=dict(a=angle.degrees)).result()

    @override
    def rotate_to_b(self, angle: Angle) -> None:
        self._execute_command("motion.move", axes=dict(b=angle.degrees)).result()

    @override
    def home_xy(self) -> None:
        self._execute_command("motion.home", "x", "y").result()

    @override
    def home_z(self) -> None:
        self._execute_command("motion.home", "z").result()


class Pneumatics(IPneumatics):
    def __init__(self, execute_command: Callable[..., Promise]) -> None:
        super().__init__()
        self._execute_command = execute_command

    @override
    def enable_vacuum(self, nozzle: int) -> Result[None, PneumaticsError]:
        self._execute_command("motion.enable_pump", nozzle).result()
        self._execute_command("motion.enable_valve", nozzle).result()
        return Ok()

    @override
    def disable_vacuum(self, nozzle: int) -> Result[None, PneumaticsError]:
        self._execute_command("motion.disable_pump", nozzle).result()
        self._execute_command("motion.disable_valve", nozzle).result()
        return Ok()


class MeasureActions(_measure.IMeasureActions):
    def __init__(self, execute_command: Callable[..., Promise]):
        super().__init__()
        self._execute_command = execute_command

    @override
    def run_vision_script(self, script: str):
        # TODO: This is not implemented at all. :)

        if script == "fiducial.py":
            result = _measure.VisionResult(is_valid=True, data=dict(center=(["218.198", "187.419"]), diameter=1))
            return Ok(result)

        return Err(_measure.VisionError("not implemented"))
