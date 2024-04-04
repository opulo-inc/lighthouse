# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.app.machine import MachineSubsystem
from glimmer.base.jsonrpc import method, service
from glimmer.base.jsonrpc.router import abort
from glimmer.base.threading.deferred import promise_for


@service(name="machine")
class MachineRPC:
    def __init__(self, machine: MachineSubsystem):
        super().__init__()
        self.machine = machine

    def _ensure_connected(self):
        if not self.machine.connected:
            abort("machine not connected", code=1)

    @property
    def controller(self):
        return self.machine.controller

    @method()
    async def status(self):
        return dict(connected=self.machine.connected)

    @method()
    async def connect(self, port: str):
        await self.machine.connect(port_name=port)

    @method()
    async def firmware_info(self):
        self._ensure_connected()
        return await promise_for(self.controller.read_firmware_info)
