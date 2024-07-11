# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Mapping
from typing import Never

from glimmer.base.jsonrpc import abort, method, service
from glimmer.base.jsonrpc.messages import Request
from glimmer.base.threading.deferred import promise_for
from glimmer.photon.subsystem import PhotonSubsystem
from glimmer.rpc import BaseRPCService

from .protocol import Photon, PhotonState


@service(name="photon")
class PhotonService(BaseRPCService):
    """RPC access to low-level Photon feeder protocol methods"""

    def __init__(self, subsystem: PhotonSubsystem):
        super().__init__()
        self._state_subscription = None
        self._subsystem = subsystem
        _ = self._subsystem.state_changed.connect(self._handle_photon_state_changed)

    def _handle_photon_state_changed(self, sender, state):
        _ = self._update_state()

    def _update_state(self):
        state = self.photon.state
        self.server.notify(Request(method="event.photon.state", params=[state]))
        return state

    def _ensure_photon(self) -> Photon:
        if not self._subsystem.photon:
            abort(msg="Machine not connected or Photon unavailable", code=1)
            return Never
        return self._subsystem.photon

    @property
    def photon(self) -> Photon:
        return self._ensure_photon()

    @method()
    async def status(self) -> PhotonState | None:
        return self._update_state()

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
    async def find_uninitialized(self) -> str | None:
        return await promise_for(self.photon.find_uninitialized)

    @method()
    async def program_floor_address(self, uuid: str, addr: int) -> None:
        return await promise_for(self.photon.program_floor_address, uuid, addr)

    @method()
    async def feed(self, addr: int, distance: int) -> int:
        return await promise_for(self.photon.feed, addr, distance)

    @method()
    async def feed_status(self, addr: int) -> bool:
        return await promise_for(self.photon.feed_status, addr)
