# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from decimal import Decimal
from typing import override

import pydantic

from glimmer.base.subsystem import SimpleSubsystem
from glimmer.project.dimensions import Location3D


class MachineSettings(pydantic.BaseModel):
    serial_port: str = ""
    velocity: Decimal = Decimal(0)
    acceleration: Decimal = Decimal(0)
    limits: Location3D = Location3D()
    park_location: Location3D = Location3D()
    homing_fiducial_location: Location3D = Location3D()
    nozzle_offset: Location3D = Location3D()


class Settings(pydantic.BaseModel):
    machine: MachineSettings = MachineSettings()


class SettingsSubsystem(SimpleSubsystem):
    settings: Settings

    @override
    def setup(self):
        self.settings = Settings()
