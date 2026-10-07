# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Final, override

from glimmer.machineio import MarlinI2CIO, MarlinRS485IO
from glimmer.machineio.gcodeio import IGCodeIO
from glimmer.machineio.i2cio import II2CIO
from glimmer.machineio.lumen_motion_controller import LumenMotionController
from glimmer.machineio.machineio import IMachineIO
from glimmer.machineio.motion_controller import IMotionController
from glimmer.machineio.rs485io import IRS485IO
from glimmer.machineio.serial_gcodeio import SerialGCodeIO
from glimmer.machineio.serialio import ISerialTextIO
from glimmer.photonio import PhotonIO
from glimmer.simulator.simulator import Simulator


@dataclass(kw_only=True)
class MachineIOShell(IMachineIO):
    simulator: Final[Simulator]
    create_serial_io: Final[Callable[[str | None], ISerialTextIO]]

    serial_io_: ISerialTextIO | None = field(init=False, default=None)
    gcodeio_: SerialGCodeIO = field(init=False)
    i2cio_: MarlinI2CIO = field(init=False)
    rs485io_: MarlinRS485IO = field(init=False)
    photonio_: PhotonIO = field(init=False)
    motion_: LumenMotionController = field(init=False)

    def __post_init__(self):
        self.gcodeio_ = SerialGCodeIO()
        self.i2cio_ = MarlinI2CIO(self.gcodeio_)
        self.rs485io_ = MarlinRS485IO(self.gcodeio_)
        self.photonio_ = PhotonIO(self.rs485io_)
        self.motion_ = LumenMotionController(gcodeio=self.gcodeio_, i2cio=self.i2cio_)

    @override
    def gcodeio(self) -> IGCodeIO:
        return self.gcodeio_

    @override
    def i2cio(self) -> II2CIO:
        return self.i2cio_

    @override
    def rs485io(self) -> IRS485IO:
        return self.rs485io_

    @override
    def photonio(self) -> PhotonIO:
        return self.photonio_

    @override
    def motion(self) -> IMotionController:
        return self.motion_

    @override
    def connect(self, port: str | None = None) -> None:
        self.serial_io_ = self.create_serial_io(port)
        self.gcodeio_.connect_to_io(self.serial_io_)

    @override
    def disconnect(self):
        self.gcodeio_.disconnect()

    @override
    def startup(self):
        pass

    @override
    def shutdown(self):
        self.disconnect()
