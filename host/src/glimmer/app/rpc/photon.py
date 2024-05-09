# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Mapping

from glimmer.app.machine import MachineSubsystem
from glimmer.base.jsonrpc import abort, method, service
from glimmer.base.threading.deferred import promise_for

from .base import AbstractRPCServerContext, BaseRPCService


@service(name="photon")
class PhotonService(BaseRPCService):
    """RPC access to low-level Photon feeder protocol methods"""

    def __init__(self, server: AbstractRPCServerContext, machine: MachineSubsystem):
        super().__init__(server)
        self.machine = machine

    def _ensure_connected(self):
        if not self.machine.connected:
            abort("machine not connected", code=1)

    @property
    def photon(self):
        self._ensure_connected()
        return self.machine.photon

    @method()
    async def get_uuid(self, addr: int) -> str | None:
        return await promise_for(self.photon.get_uuid, addr)

    @method()
    async def scan(self, start: int = 1, end: int = 50) -> Mapping[str, str]:
        result = await promise_for(self.photon.scan, start, end)
        return {str(k): v for k, v in result.items()}

    @method()
    async def get_protocol_version(self, addr: int) -> int | None:
        return await promise_for(self.photon.get_protocol_version, addr)

    @method()
    async def initialize(self, addr: int, uuid: str) -> None:
        return await promise_for(self.photon.initialize, addr, uuid)

    @method()
    async def identify(self, uuid: str) -> None:
        return await promise_for(self.photon.identify, uuid)

    @method()
    async def get_address(self, uuid: str) -> int | None:
        return await promise_for(self.photon.get_address, uuid)

    @method()
    async def program_floor_address(self, uuid: str, addr: int) -> None:
        return await promise_for(self.photon.program_floor_address, uuid, addr)

    @method()
    async def feed(self, addr: int, distance: int) -> int:
        return await promise_for(self.photon.feed, addr, distance)

    @method()
    async def feed_status(self, addr: int) -> bool:
        return await promise_for(self.photon.feed_status, addr)
