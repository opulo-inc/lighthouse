# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from collections.abc import Generator
from typing import Any

from glimmer.common.fura import IServiceContext
from glimmer.common.math.vec3d import Vec3D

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

    def run_action(self, action: _move.Actions | _measure.Actions | Exception):
        context = self.context
        match action:
            case _move.ApplyVelocityAndAcceleration():
                # TODO: Handle velocity and acceleration
                pass
            case _move.MoveToSafeZ():
                context.execute_command("motion.move", axes=dict(z=action.safe_z)).result()
            case _move.MoveTo():
                context.execute_command("motion.move", axes=action.axes).result()
            case _measure.MoveToXY():
                return _move.generate_move(
                    destination=Vec3D(
                        action.destination.x,
                        action.destination.y,
                        self.motion_params.config.safe_z,
                    ),
                    motion_params=self.motion_params,
                    safe_z=True,
                )
            case _measure.RunVisionScript():
                # TODO: implementation
                pass
            case Exception():
                raise action

        return None

    def run_until_complete(self, gen):
        last = None

        while True:
            try:
                action = gen.send(last)
                last = self.run_action(action)

                if isinstance(last, Generator):
                    last = self.run_until_complete(last)
            except StopIteration:
                break

        return last

    def move(self, destination, *, apply_calibration=True, safe_z=True):
        return self.run_until_complete(
            _move.generate_move(
                destination, motion_params=self.motion_params, apply_calibration=apply_calibration, safe_z=safe_z
            )
        )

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
