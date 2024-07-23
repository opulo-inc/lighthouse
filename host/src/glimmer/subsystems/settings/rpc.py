# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common.fura import IServiceContext
from glimmer.common.jsonrpc import Notification, group, method
from glimmer.subsystems.rpc.subsystem import notify

from .subsystem import Settings


@group("settings")
class SettingsRPC:
    def __init__(self, context: IServiceContext):
        super().__init__()
        self.context = context
        context.listen("settings.on_changed", self._handle_settings_changed)

    def _handle_settings_changed(self, state):
        notify(Notification("event.settings.state", state))

    @method()
    async def get(self):
        return await self.context.execute_command("settings.get")

    @method()
    async def set(self, settings: Settings):
        return await self.context.execute_command("settings.set", settings)
