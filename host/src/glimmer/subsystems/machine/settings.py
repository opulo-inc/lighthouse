# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from decimal import Decimal

import pydantic

from glimmer.subsystems.project.dimensions import Location3D


class MachineSettings(pydantic.BaseModel):
    serial_port: str = ""
    velocity: Decimal = Decimal(0)
    acceleration: Decimal = Decimal(0)
    limits: Location3D = Location3D()
    park_location: Location3D = Location3D()
    homing_fiducial_location: Location3D = Location3D()
    nozzle_offset: Location3D = Location3D()
