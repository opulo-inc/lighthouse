# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from decimal import Decimal

from glimmer.app.machine import MachineState, MachineSubsystem
from glimmer.base.jsonrpc import Request, abort, method, service
from glimmer.base.threading.deferred import promise_for

from .base import AbstractRPCServerContext, BaseRPCService


@service(name="machine")
class MachineService(BaseRPCService):
    def __init__(self, server: AbstractRPCServerContext, machine: MachineSubsystem):
        super().__init__(server)
        self.machine = machine
        _ = machine.state_changed.connect(self._on_machine_state_updated)

    def _on_machine_state_updated(self, machine, state):
        self.server.notify(Request(method="event.machine.state", params=[state]))

    def _ensure_connected(self):
        if not self.machine.connected:
            abort("machine not connected", code=1)

    @property
    def controller(self):
        self._ensure_connected()
        return self.machine.controller

    @method()
    async def status(self) -> MachineState:
        return self.machine.update_state()

    @method()
    async def connect(self, port: str):
        await self.machine.connect(port_name=port)

    @method()
    async def firmware_info(self):
        return await promise_for(self.controller.read_firmware_info)

    @method()
    async def debug_info(self):
        return await promise_for(self.controller.read_debug_info)

    @method()
    async def gcode(self, command: str) -> str:
        return await promise_for(self.controller.gcode, command)

    @method()
    async def home(self, *, x: bool = False, y: bool = False, z: bool = False):
        axes = filter(None, ["x" if x else None, "y" if y else None, "z" if z else None])
        if not axes:
            return None

        return await promise_for(self.controller.home, *axes)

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

        return await promise_for(self.controller.move, **axes)

    @method()
    async def finish_moves(self):
        return await promise_for(self.controller.finish_moves)

    @method()
    async def position(self):
        result = await promise_for(self.controller.read_position)
        return {k: float(v) for k, v in result.__dict__.items()}

    @method()
    async def enable_movement(self):
        return await promise_for(self.controller.enable_movement)

    @method()
    async def disable_movement(self):
        return await promise_for(self.controller.disable_movement)

    @method()
    async def enable_light(self, which: str, *, color: tuple[int, int, int] = (255, 255, 255)):
        return await promise_for(self.controller.enable_light, which, color=color)

    @method()
    async def disable_light(self, which: str):
        return await promise_for(self.controller.disable_light, which)

    @method()
    async def enable_pump(self, which: str):
        return await promise_for(self.controller.enable_pump, which)

    @method()
    async def disable_pump(self, which: str):
        return await promise_for(self.controller.disable_pump, which)

    @method()
    async def enable_valve(self, which: str):
        return await promise_for(self.controller.enable_valve, which)

    @method()
    async def disable_valve(self, which: str):
        return await promise_for(self.controller.disable_valve, which)

    @method()
    async def pressure(self, which: str) -> float:
        return await promise_for(self.controller.read_pressure, which)
