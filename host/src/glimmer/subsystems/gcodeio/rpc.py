# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from glimmer.common.fura import IServiceContext
from glimmer.common.jsonrpc import Notification, group, method
from glimmer.subsystems.rpc import notify

from .subsystem import GCodeIOState


@group("gcodeio")
class GCodeIORPC:
    def __init__(self, context: IServiceContext):
        super().__init__()
        self.context = context
        # TODO: Should I move this elsewhere? It would allow the RPC service to take just RuntimeContext.
        context.listen("gcodeio.on_state_changed", self._handle_state_changed)

    def _handle_state_changed(self, state):
        _ = self._notify_state(state)

    def _notify_state(self, state):
        notify(Notification("event.gcodeio.state", state))
        return state

    @method()
    async def status(self) -> GCodeIOState:
        state = await self.context.execute_command("gcodeio.get_state")
        # TODO: This probably doesn't need to trigger a notification as well?
        self._notify_state(state)
        return state

    @method()
    async def connect(self, port: str):
        # TODO: This should probably go away, and just use settings to change the port?
        return await self.context.execute_command("gcodeio.connect", port=port)

    @method()
    async def send(self, command: str) -> str:
        return await self.context.execute_command("gcodeio.send", command)
