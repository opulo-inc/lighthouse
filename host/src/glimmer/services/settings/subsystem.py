# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import override

import pydantic

from glimmer.common.subsystem import SimpleSubsystem
from glimmer.services.machine.settings import MachineSettings


class Settings(pydantic.BaseModel):
    machine: MachineSettings = MachineSettings()


class SettingsSubsystem(SimpleSubsystem):
    settings: Settings

    @override
    def setup(self):
        self.settings = Settings()


def setup_subsystem(context):
    from .rpc import SettingsRPC

    subsystem = SettingsSubsystem()
    context.register_subsystem(SettingsSubsystem, subsystem)
    context.register_rpc(SettingsRPC(subsystem))

    return subsystem
