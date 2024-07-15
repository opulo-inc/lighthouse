# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import override

import pydantic
from blinker import Signal

from glimmer.common import logging
from glimmer.common.subsystem import SimpleSubsystem
from glimmer.machine import serialio
from glimmer.machine.gcodeio import GCodeIO

log = logging.bind(prefix="gcodeio")


class GCodeIOState(pydantic.BaseModel):
    connected: bool = False
    port: str | None = None


class GCodeIOSubsystem(SimpleSubsystem):
    _serial: serialio.AbstractSerialTextIO | None = None
    _gcodeio: GCodeIO | None = None

    state: GCodeIOState
    state_changed: Signal
    on_connected: Signal

    def __init__(self):
        super().__init__()
        self.state = GCodeIOState()
        self.state_changed = Signal()
        self.on_connected = Signal()

    @property
    def connected(self):
        return self._gcodeio is not None and not self._gcodeio.stopped

    @property
    def port(self) -> str | None:
        return self._serial and self._serial.name

    @property
    def gcodeio(self) -> GCodeIO | None:
        return self._gcodeio

    def _update_state(self):
        self.state.connected = self.connected
        self.state.port = self.port
        _ = self.state_changed.send(self, state=self.state)
        return self.state

    @override
    def stop(self):
        super().stop()
        self.disconnect()

    def connect(
        self,
        *,
        port_name: str,
    ):
        if self.connected:
            assert self._gcodeio is not None

            if self._gcodeio.io.name == port_name:
                logging.info(f"already connected to {port_name}, doing nothing")
                return

            msg = "already connected!"
            raise ValueError(msg)

        log.info(f"connecting to {port_name}...")

        self._serial = serialio.open(port_name)
        self._gcodeio = GCodeIO(self._serial)
        self._gcodeio.start()

        log.success("connected")

        _ = self._update_state()
        _ = self.on_connected.send()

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

        _ = self._update_state()
