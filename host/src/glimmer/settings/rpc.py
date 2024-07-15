# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import override

from glimmer.common.jsonrpc import method, service
from glimmer.services.rpc.base import BaseRPCService
from glimmer.settings.subsystem import Settings, SettingsSubsystem


@service(name="settings")
class SettingsRPC(BaseRPCService):
    def __init__(self, subsystem: SettingsSubsystem):
        super().__init__()
        self.subsystem = subsystem

    @property
    def settings(self):
        return self.subsystem.settings

    @override
    async def setup(self) -> None:
        pass

    @method()
    async def get(self):
        return self.subsystem.settings

    @method()
    async def set(self, settings: Settings):
        self.subsystem.settings = settings
