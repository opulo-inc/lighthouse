# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from decimal import Decimal

from glimmer.common.jsonrpc import Request, abort, group, method
from glimmer.subsystems.dispatcher import defer
from glimmer.subsystems.rpc import notify

from .events import on_state_changed
from .subsystem import MotionState, MotionSubsystem


@group("motion")
class MotionRPC:
    def __init__(self, subsystem: MotionSubsystem):
        super().__init__()
        self.subsystem = subsystem
        _ = on_state_changed.connect(self._handle_motion_state_changed)

    def _handle_motion_state_changed(self, sender, state):
        notify(Request.create_notification_with_model("event.motion.state", state))

    @property
    def controller(self):
        if self.subsystem.controller is None:
            return abort("motion unavailable, not connected to controller", code=1)
        return self.subsystem.controller

    @method()
    async def status(self) -> MotionState:
        return self.subsystem.update_state()

    @method()
    async def firmware_info(self):
        return await defer(self.controller.read_firmware_info)

    @method()
    async def debug_info(self):
        return await defer(self.controller.read_debug_info)

    @method()
    async def home(self, *, x: bool = False, y: bool = False, z: bool = False):
        axes = filter(None, ["x" if x else None, "y" if y else None, "z" if z else None])
        if not axes:
            return None

        return await defer(self.controller.home, *axes)

    @method()
    async def move(
        self,
        *,
        x: float | None = None,
        y: float | None = None,
        z: float | None = None,
        a: float | None = None,
        b: float | None = None,
    ):
        axes: dict[str, Decimal] = {}

        for k, v in dict(x=x, y=y, z=z, a=a, b=b).items():
            if v is None:
                continue

            axes[k] = Decimal(v)

        if not axes:
            return None

        return await defer(self.controller.move, **axes)

    @method()
    async def finish_moves(self):
        return await defer(self.controller.finish_moves)

    @method()
    async def position(self):
        result = await defer(self.controller.read_position)
        return {k: float(v) for k, v in result.__dict__.items()}

    @method()
    async def enable_movement(self):
        return await defer(self.controller.enable_movement)

    @method()
    async def disable_movement(self):
        return await defer(self.controller.disable_movement)

    @method()
    async def set_light(self, which: str, color: tuple[int, int, int, int]):
        return await defer(self.controller.set_light, which=which, color=color)

    @method()
    async def enable_pump(self, which: str):
        return await defer(self.controller.enable_pump, which)

    @method()
    async def disable_pump(self, which: str):
        return await defer(self.controller.disable_pump, which)

    @method()
    async def enable_valve(self, which: str):
        return await defer(self.controller.enable_valve, which)

    @method()
    async def disable_valve(self, which: str):
        return await defer(self.controller.disable_valve, which)

    @method()
    async def pressure(self, which: str) -> float:
        return await defer(self.controller.read_pressure, which)
