# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import TYPE_CHECKING, override

import pydantic

from glimmer.common import logging

from .gcodeio import GCodeIOError
from .lumen_motion_controller import LumenMotionController, LumenMotionControllerSettings
from .machineio import IMachineIO
from .marlin_i2cio import MarlinI2CIO
from .marlin_rs485io import MarlinRS485IO
from .serial_gcodeio import SerialGCodeIO

if TYPE_CHECKING:
    from glimmer.photonio.photonio import PhotonIO


class LumenMachineIOSettings(pydantic.BaseModel):
    port: str | None = None
    motion: LumenMotionControllerSettings = pydantic.Field(default_factory=LumenMotionControllerSettings)


class LumenMachineIO(IMachineIO):
    def __init__(self, *, settings: LumenMachineIOSettings | None = None) -> None:
        from glimmer.photonio.photonio import PhotonIO  # noqa: PLC0415 - required to avoid circular imports

        super().__init__()
        self._log = logging.named("machineio")

        self.settings: LumenMachineIOSettings = settings if settings is not None else LumenMachineIOSettings()

        self._gcodeio: SerialGCodeIO = SerialGCodeIO()
        self._i2cio = MarlinI2CIO(self._gcodeio)
        self._rs485io = MarlinRS485IO(self._gcodeio)
        self._photonio = PhotonIO(self._rs485io)
        self._motion = LumenMotionController(
            gcodeio=self._gcodeio,
            i2cio=self._i2cio,
            settings=self.settings.motion,
        )

    @override
    def gcodeio(self) -> SerialGCodeIO:
        return self._gcodeio

    @override
    def i2cio(self) -> MarlinI2CIO:
        return self._i2cio

    @override
    def rs485io(self) -> MarlinRS485IO:
        return self._rs485io

    @override
    def photonio(self) -> PhotonIO:
        return self._photonio

    @override
    def motion(self) -> LumenMotionController:
        return self._motion

    @override
    def startup(self):
        if self.settings.port is not None:
            try:
                self.connect()
            except GCodeIOError as err:
                self._log.error("failed to connect to serial port during startup", err=err)
                # Error is swallowed here.

    @override
    def shutdown(self):
        self.disconnect()

    @override
    def connect(self, port: str | None = None):
        if port is not None:
            self.settings.port = port

        if port := self.settings.port:
            self._gcodeio.connect_to_port(port)
            self._log.success(f"connected to serial port at {port}")
        else:
            self._log.warning("not connected, no port available")

    @override
    def disconnect(self):
        self._gcodeio.disconnect()
