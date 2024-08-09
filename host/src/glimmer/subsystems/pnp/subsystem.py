# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common.fura import IServiceContext
from glimmer.subsystems.pnp.core import ActionMoveTo, MotionParams, MoveError, generate_move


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
        self.motion_params = MotionParams()

    def move(self, destination, *, apply_calibration=True, safe_z=True):
        for action in generate_move(
            destination, motion_params=self.motion_params, apply_calibration=apply_calibration, safe_z=safe_z
        ):
            match action:
                case ActionMoveTo():
                    # TODO: Handle velocity and acceleration
                    self.context.execute_command("motion.move", axes=action.axes).result()
                case MoveError():
                    raise action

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
