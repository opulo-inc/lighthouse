# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Callable
from decimal import Decimal
from typing import override

from glimmer.common.fura import IServiceContext
from glimmer.common.math import Vec3D
from glimmer.common.result import Err
from glimmer.common.threading import Promise

from . import _measure, _move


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
        self.motion_params = _move.MotionParams()
        self.move_actions = MoveActions(self.context.execute_command)
        self.measure_action = MeasureActions(self.context.execute_command, self.move)

    def move(self, destination, *, apply_calibration=True, safe_z=True):
        result = _move.perform_move(
            self.move_actions,
            self.motion_params,
            destination=destination,
            apply_calibration=apply_calibration,
            safe_z=safe_z,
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

    def measure(self):
        # TODO: implementation
        # - What are we measuring?
        # - How should it be measured?
        # - What results are we expecting?
        pass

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


class MoveActions(_move.IMoveActions):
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
    def move_to(self, **axes: Decimal) -> None:
        self._execute_command("motion.move", axes=axes).result()


class MeasureActions(_measure.IMeasureActions):
    def __init__(self, execute_command: Callable[..., Promise], move):
        super().__init__()
        self._execute_command = execute_command
        self._move = move

    @override
    def move_to(self, destination: Vec3D):
        return self._move(destination)

    @override
    def run_vision_script(self, script: str):
        # TODO: This is not implemented at all. :)
        return Err(_measure.VisionError("not implemented"))
