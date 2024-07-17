# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from glimmer.common import logging

from . import _pyserial_serialio, events
from ._marlin_i2cio import MarlinI2CIO
from ._marlin_rs485io import MarlinRS485IO
from ._serial_gcodeio import SerialGCodeIO
from .gcodeio import AbstractGCodeIO
from .i2cio import AbstractI2CIO
from .rs485io import AbstractRS485IO
from .serialio import AbstractSerialTextIO

log = logging.bind(prefix="gcodeio")


class GCodeIOSubsystem:
    _serial: AbstractSerialTextIO | None = None
    _gcodeio: SerialGCodeIO | None = None
    _rs485io: MarlinRS485IO | None = None
    _i2cio: MarlinI2CIO | None = None

    def __init__(self):
        super().__init__()

    @property
    def connected(self):
        return self._gcodeio is not None and not self._gcodeio.stopped

    @property
    def port(self) -> str | None:
        return self._serial and self._serial.name

    @property
    def gcodeio(self) -> AbstractGCodeIO | None:
        return self._gcodeio

    @property
    def rs485io(self) -> AbstractRS485IO | None:
        if self._gcodeio is None:
            return None

        if self._rs485io is None:
            self._rs485io = MarlinRS485IO(self._gcodeio)

        return self._rs485io

    @property
    def i2cio(self) -> AbstractI2CIO | None:
        if self._gcodeio is None:
            return None

        if self._i2cio is None:
            self._i2cio = MarlinI2CIO(self._gcodeio)

        return self._i2cio

    def connect(
        self,
        *,
        port: str,
    ):
        if self.connected:
            assert self._gcodeio is not None

            if self._gcodeio.io.name == port:
                logging.info(f"already connected to {port}, doing nothing")
                return

            msg = "already connected!"
            raise ValueError(msg)

        log.info(f"connecting to {port}...")

        self._serial = _pyserial_serialio.open(port)
        self._gcodeio = SerialGCodeIO(self._serial)
        self._gcodeio.start()

        log.success("connected")

        _ = events.on_connected.send(self, port=port)

    def disconnect(self):
        did_disconnect = False

        if self._serial:
            self._serial.close()
            self._serial = None
            did_disconnect = True

        if self._gcodeio:
            self._gcodeio.stop()
            self._gcodeio = None
            did_disconnect = True

        if did_disconnect:
            log.success("disconnected")
            _ = events.on_disconnected.send(self)

    def send(self, command: str) -> str:
        if self.gcodeio is None:
            msg = "Not connected"
            raise RuntimeError(msg)
        return self.gcodeio.send(command).result()


def setup_subsystem(context):
    from .rpc import GCodeIORPC

    subsystem = GCodeIOSubsystem()
    context.register_subsystem(GCodeIOSubsystem, subsystem)
    context.register_rpc(GCodeIORPC(subsystem))
    context.on_stop.connect(lambda *_: subsystem.disconnect(), weak=False)

    return subsystem
