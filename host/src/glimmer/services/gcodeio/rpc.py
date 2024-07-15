# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pydantic

from glimmer.common.jsonrpc import Request, method, service
from glimmer.services.dispatcher import defer
from glimmer.services.gcodeio.service import GCodeIOSubsystem
from glimmer.services.rpc.base import BaseRPCService

from . import events


class GCodeIOState(pydantic.BaseModel):
    connected: bool = False
    port: str | None = None


@service(name="gcodeio")
class GCodeIORPC(BaseRPCService):
    def __init__(self, subsystem: GCodeIOSubsystem):
        super().__init__()
        self.subsystem = subsystem
        _ = events.connected.connect(self._handle_connected)
        _ = events.disconnected.connect(self._handle_connected)

    def _handle_connected(self, sender, *, port):
        _ = self._update_state()

    def _handle_disconnected(self, sender):
        _ = self._update_state()

    def _update_state(self):
        state = GCodeIOState(
            connected=self.subsystem.connected,
            port=self.subsystem.port,
        )
        self.server.notify(Request(method="event.gcodeio.state", params=[state]))
        return state

    @method()
    async def status(self) -> GCodeIOState:
        return self._update_state()

    @method()
    async def connect(self, port: str):
        await defer(self.subsystem.connect, port=port)

    @method()
    async def send(self, command: str) -> str:
        return await defer(self.subsystem.send, command)
