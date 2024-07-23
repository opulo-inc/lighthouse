# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from decimal import Decimal

from glimmer.common.fura import IServiceContext
from glimmer.common.jsonrpc import Notification, group, method
from glimmer.subsystems.rpc import notify

from .subsystem import MotionState


@group("motion")
class MotionRPC:
    def __init__(self, context: IServiceContext):
        super().__init__()
        self.context = context
        context.listen("motion.on_state_changed", self._handle_motion_state_changed)

    def _handle_motion_state_changed(self, state):
        notify(Notification("event.motion.state", state))

    @method()
    async def status(self) -> MotionState:
        return await self.context.execute_command("motion.get_state")

    @method()
    async def firmware_info(self) -> str | None:
        return await self.context.execute_command("motion.read_firmware_info")

    @method()
    async def debug_info(self) -> str | None:
        return await self.context.execute_command("motion.read_debug_info")

    @method()
    async def home(self, *, x: bool = False, y: bool = False, z: bool = False):
        axes = filter(None, ["x" if x else None, "y" if y else None, "z" if z else None])
        if not axes:
            return None

        return await self.context.execute_command("motion.home", *axes)

    @method()
    async def move(
        self,
        *,
        x: str | float | None = None,
        y: str | float | None = None,
        z: str | float | None = None,
        a: str | float | None = None,
        b: str | float | None = None,
    ):
        axes: dict[str, Decimal] = {}

        for k, v in dict(x=x, y=y, z=z, a=a, b=b).items():
            if v is None:
                continue

            axes[k] = Decimal(v)

        if not axes:
            return None

        return await self.context.execute_command("motion.move", **axes)

    @method()
    async def finish_moves(self):
        return await self.context.execute_command("motion.finish_moves")

    @method()
    async def position(self):
        result = await self.context.execute_command("motion.read_position")
        return {k: float(v) for k, v in result.__dict__.items()}

    @method()
    async def enable_movement(self):
        return await self.context.execute_command("motion.enable_movement")

    @method()
    async def disable_movement(self):
        return await self.context.execute_command("motion.disable_movement")

    @method()
    async def set_light(self, which: str, color: tuple[int, int, int, int]):
        return await self.context.execute_command("motion.set_light", which, color)

    @method()
    async def enable_pump(self, which: str):
        return await self.context.execute_command("motion.enable_pump", which)

    @method()
    async def disable_pump(self, which: str):
        return await self.context.execute_command("motion.disable_pump", which)

    @method()
    async def enable_valve(self, which: str):
        return await self.context.execute_command("motion.enable_valve", which)

    @method()
    async def disable_valve(self, which: str):
        return await self.context.execute_command("motion.disable_valve", which)

    @method()
    async def pressure(self, which: str) -> float:
        return await self.context.execute_command("motion.read_pressure", which)
