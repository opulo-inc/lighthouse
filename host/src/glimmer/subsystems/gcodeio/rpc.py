# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common.jsonrpc import Request, group, method
from glimmer.subsystems.dispatcher import defer
from glimmer.subsystems.rpc import notify

from . import events
from .subsystem import GCodeIOState, GCodeIOSubsystem


@group("gcodeio")
class GCodeIORPC:
    def __init__(self, subsystem: GCodeIOSubsystem):
        super().__init__()
        self.subsystem = subsystem
        _ = events.on_state_changed.connect(self._handle_state_changed)

    def _handle_state_changed(self, sender, *, state):
        _ = self._notify_state(state)

    def _notify_state(self, state):
        notify(Request.create_notification_with_model("event.gcodeio.state", state))
        return state

    @method()
    async def status(self) -> GCodeIOState:
        return self._notify_state(self.subsystem.state)

    @method()
    async def connect(self, port: str):
        # TODO: This should probably go away, and just use settings to change the port?
        return await defer(self.subsystem.connect, port=port)

    @method()
    async def send(self, command: str) -> str:
        return await defer(self.subsystem.send, command)
