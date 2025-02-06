# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path
from typing import ClassVar, override

import pydantic

from glimmer import settings, simulator
from glimmer.common import logging
from glimmer.machineio.gcodeio import GCodeIOError
from glimmer.photonio.photonio import PhotonIO

from .lumen_motion_controller import LumenMotionController, LumenMotionControllerSettings
from .machineio import IMachineIO
from .marlin_i2cio import MarlinI2CIO
from .marlin_rs485io import MarlinRS485IO
from .pyserial_list_devices import list_devices
from .serial_gcodeio import SerialGCodeIO

_LUMEN_MOBO_USB_IDS = {
    "0483:5740",
}


class LumenMachineIOSettings(pydantic.BaseModel):
    SETTINGS_SECTION: ClassVar[str] = "machineio"

    port: str | None = None
    motion: LumenMotionControllerSettings = pydantic.Field(default_factory=LumenMotionControllerSettings)


class LumenMachineIO(IMachineIO):
    def __init__(self, *, settings: LumenMachineIOSettings | None = None) -> None:
        super().__init__()
        self._log = logging.bind(prefix="machineio")

        self.settings = settings if settings is not None else self.load_settings()

        self._gcodeio: SerialGCodeIO = SerialGCodeIO()
        self._i2cio = MarlinI2CIO(self._gcodeio)
        self._rs485io = MarlinRS485IO(self._gcodeio)
        self._photonio = PhotonIO(self._rs485io)
        self._motion = LumenMotionController(gcodeio=self._gcodeio, i2cio=self._i2cio)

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

    def load_settings(self) -> LumenMachineIOSettings:
        settings_, err = settings.get_section_as_model(LumenMachineIOSettings)
        if err:
            self._log.warning("couldn't load settings, using defaults", err=err)
        else:
            self._log.success("loaded existing settings")

        self.settings = settings_
        return self.settings

    def save_settings(self) -> LumenMachineIOSettings:
        settings.update_section_from_model(self.settings)
        return self.settings

    def startup(self, port: str | None = None):
        if port is None:
            port = self._find_serial_port()

        if port:
            try:
                self._gcodeio.connect_to_port(port)
            except GCodeIOError as err:
                self._log.error("failed to connect to serial port during startup", err=err)

    def shutdown(self):
        if self._gcodeio.connected():
            self._gcodeio.disconnect()

    def _find_serial_port(self) -> str | None:
        """Attempts to find the Lumen motherboard's serial port, also automatically detects a running simulator's port
        as well."""
        # Check if the simulator is running.
        if port := simulator.get_running_instance():
            self._log.success(f"found simulator serial port at {port}")
            return port

        # Next, check for the port specified in settings.
        port = self.settings.port
        if port:
            if Path(port).exists():
                self._log.success(f"found serial port from settings at {port}")
                return port
            self._log.warning(f"serial port {port} specified in settings does not exist")

        # Finally, check for the lumen motherboard by USB ID.
        for device in list_devices():
            if device.usb_id in _LUMEN_MOBO_USB_IDS:
                port = device.path
                self._log.success(f"found Lumen motherboard serial port at {port}")
                return port

        self._log.warning("no serial port specified and unable to find Lumen motherboard serial port automatically")
        return None
