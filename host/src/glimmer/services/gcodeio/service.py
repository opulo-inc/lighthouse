# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import override

from glimmer.common import logging
from glimmer.common.subsystem import SimpleSubsystem

from . import events, serialio
from .gcodeio import GCodeIO

log = logging.bind(prefix="gcodeio")


class GCodeIOSubsystem(SimpleSubsystem):
    _serial: serialio.AbstractSerialTextIO | None = None
    _gcodeio: GCodeIO | None = None

    def __init__(self):
        super().__init__()

    @property
    def connected(self):
        return self._gcodeio is not None and not self._gcodeio.stopped

    @property
    def port(self) -> str | None:
        return self._serial and self._serial.name

    @property
    def gcodeio(self) -> GCodeIO | None:
        return self._gcodeio

    @override
    def stop(self):
        super().stop()
        self.disconnect()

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

        self._serial = serialio.open(port)
        self._gcodeio = GCodeIO(self._serial)
        self._gcodeio.start()

        log.success("connected")

        _ = events.connected.send(self, port=port)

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
            _ = events.disconnected.send(self)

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
    return subsystem
