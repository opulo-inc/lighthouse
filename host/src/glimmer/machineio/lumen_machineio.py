# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import override

from glimmer import settings
from glimmer.common import logging
from glimmer.photonio.photonio import PhotonIO

from .lumen_motion_controller import LumenMotionController
from .machineio import IMachineIO
from .marlin_i2cio import MarlinI2CIO
from .marlin_rs485io import MarlinRS485IO
from .serial_gcodeio import SerialGCodeIO


class LumenMachineIO(IMachineIO):
    def __init__(self) -> None:
        super().__init__()
        self._gcodeio: SerialGCodeIO = SerialGCodeIO()
        self._i2cio = MarlinI2CIO(self._gcodeio)
        self._rs485io = MarlinRS485IO(self._gcodeio)
        self._photonio = PhotonIO(self._rs485io)
        self._motion = LumenMotionController(gcodeio=self._gcodeio, i2cio=self._i2cio)
        self._log = logging.bind(prefix="machineio")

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

    def startup(self):
        log = logging.bind(prefix="machineio")

        gcodeio_settings = settings.get_section("gcodeio", {})
        port = gcodeio_settings.get("port", None)

        if port is not None:
            log.info(f"connecting to port {port} from settings")

            try:
                self._gcodeio.connect_to_port(port=port)
            except Exception as err:  # noqa: BLE001
                log.error("failed to connect from settings", err=err)

        # Save the settings whenever the machine successfully connects.
        self._gcodeio.on_connected(lambda port: settings.update_section("gcodeio", dict(port=port)))

    def shutdown(self):
        if self._gcodeio.connected():
            self._gcodeio.disconnect()
