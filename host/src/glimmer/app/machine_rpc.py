# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.app.machine import MachineSubsystem
from glimmer.base.jsonrpc import method, service
from glimmer.base.threading.deferred import promise_for


@service(name="machine")
class MachineRPC:
    def __init__(self, machine: MachineSubsystem):
        super().__init__()
        self.machine = machine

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
        return await promise_for(self.controller.read_firmware_info)
