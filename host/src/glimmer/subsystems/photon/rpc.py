# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Mapping

from glimmer.common.fura import IServiceContext
from glimmer.common.jsonrpc import Notification, group, method
from glimmer.subsystems.rpc import notify

from .protocol import PhotonState


@group("photon")
class PhotonRPC:
    """RPC access to low-level Photon feeder protocol methods"""

    def __init__(self, context: IServiceContext):
        super().__init__()
        self.context = context
        context.listen("photon.on_state_changed", self._handle_state_changed)

    def _handle_state_changed(self, state):
        notify(Notification("event.photon.state", state))

    @method()
    async def status(self) -> PhotonState:
        return await self.context.execute_command("photon.get_state")

    @method()
    async def get_uuid(self, addr: int) -> str | None:
        return await self.context.execute_command("photon.get_uuid", addr)

    @method()
    async def scan(self, start: int = 1, end: int = 50) -> Mapping[str, str]:
        result = await self.context.execute_command("photon.scan", start, end)
        return {str(k): v for k, v in result.items()}

    @method()
    async def get_protocol_version(self, addr: int) -> int | None:
        return await self.context.execute_command("photon.get_protocol_version", addr)

    @method()
    async def initialize(self, addr: int, uuid: str) -> None:
        return await self.context.execute_command("photon.initialize", addr, uuid)

    @method()
    async def identify(self, uuid: str) -> None:
        return await self.context.execute_command("photon.identify", uuid)

    @method()
    async def get_address(self, uuid: str) -> int | None:
        return await self.context.execute_command("photon.get_address", uuid)

    @method()
    async def find_uninitialized(self) -> str | None:
        return await self.context.execute_command("photon.find_uninitialized")

    @method()
    async def program_floor_address(self, uuid: str, addr: int) -> None:
        return await self.context.execute_command("photon.program_floor_address", uuid, addr)

    @method()
    async def feed(self, addr: int, distance: int) -> int:
        return await self.context.execute_command("photon.feed", addr, distance)

    @method()
    async def feed_status(self, addr: int) -> bool:
        return await self.context.execute_command("photon.feed_status", addr)
