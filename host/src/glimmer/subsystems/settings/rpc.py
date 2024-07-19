# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common.jsonrpc import group, method
from glimmer.common.jsonrpc.messages import Request
from glimmer.subsystems.dispatcher import defer
from glimmer.subsystems.rpc.subsystem import notify

from .events import on_settings_changed
from .subsystem import Settings, SettingsSubsystem


@group("settings")
class SettingsRPC:
    def __init__(self, subsystem: SettingsSubsystem):
        super().__init__()
        self.subsystem = subsystem
        _ = on_settings_changed.connect(self._handle_settings_changed)

    def _handle_settings_changed(self, sender, *, settings):
        _ = self._notify_state(settings)

    def _notify_state(self, state):
        notify(Request.create_notification_with_model("event.settings.state", state))
        return state

    @property
    def settings(self):
        return self.subsystem.settings

    @method()
    async def get(self):
        return self._notify_state(self.settings)

    @method()
    async def set(self, settings: Settings):
        return await defer(self.subsystem.update, settings)
