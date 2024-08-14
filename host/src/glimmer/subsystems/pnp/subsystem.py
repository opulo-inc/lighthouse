# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Callable
from decimal import Decimal
from typing import override

from glimmer.common.fura import IServiceContext
from glimmer.common.math import Vec2D, Vec3D
from glimmer.common.result import Err
from glimmer.common.threading import Promise

from . import _calibrate, _measure, _move


def setup_subsystem(context: IServiceContext):
    _ = PickAndPlaceService(context)

    # TODO: Figure out how to wire up machine homed event to set motion_params.state.is_homed

    context.register_command("pnp.calibrate", lambda: None)
    context.register_command("pnp.move", lambda: None)
    context.register_command("pnp.measure", lambda: None)
    context.register_command("pnp.feed", lambda: None)
    context.register_command("pnp.pick", lambda: None)
    context.register_command("pnp.place", lambda: None)
    context.register_command("pnp.discard", lambda: None)
    context.register_command("pnp.change_nozzle", lambda: None)


class PickAndPlaceService:
    def __init__(self, context: IServiceContext):
        super().__init__()
        self.context = context
        self.mover = _move.Mover(
            actions=MoveActions(self.context.execute_command),
            config=_move.MoverConfig(),
        )
        self.measurer = _measure.Measurer(
            mover=self.mover,
            actions=MeasureActions(self.context.execute_command),
        )
        self.calibrator = _calibrate.Calibrator(
            mover=self.mover,
            measurer=self.measurer,
        )

    def move(self, destination: Vec3D, *, apply_calibration=True, safe_z=True):
        result = self.mover.perform_move(destination=destination, safe_z=safe_z)
        return result.unwrap()

    def measure(self):
        # TODO: implementation
        # - What are we measuring?
        # - How should it be measured?
        # - What results are we expecting?
        pass

    def measure_fiducial(self, location: Vec2D):
        result = _measure.perform_fiducial_measurement(
            self.measurer,
            fiducial_location=location,
            attempts=3,
        )
        return result.unwrap()

    def calibrate(self):
        # TODO: implementation
        # - What are we calibrating? X/Y, Nozzle runout?
        # - Calibration loop:
        #   - Move to measurement point
        #   - Take measurement
        #   - Check measurement, if within tolerance, break
        #   - Adjust
        # - If too many attempts, return error
        pass

    def calibrate_xy(self):
        result = self.calibrator.perform_xy_calibration()
        return result.unwrap()

    def feed(self):
        # TODO: implementation
        pass

    def pick(self):
        # TODO: implementation
        # - Are we picking a *part* or just picking from a *location*?
        pass

    def place(self):
        # TODO: implementation
        # - Are we placing on a *placement* or just placing on a *location*?
        pass

    def discard(self):
        # TODO: implementation
        pass

    def change_nozzle(self):
        # TODO: implementation
        pass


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
    def home_xy(self) -> None:
        self._execute_command("motion.home", axes=("x", "y")).result()

    @override
    def home_z(self) -> None:
        self._execute_command("motion.home", axes=("z")).result()


class MeasureActions(_measure.IMeasureActions):
    def __init__(self, execute_command: Callable[..., Promise]):
        super().__init__()
        self._execute_command = execute_command

    @override
    def run_vision_script(self, script: str):
        # TODO: This is not implemented at all. :)
        return Err(_measure.VisionError("not implemented"))
