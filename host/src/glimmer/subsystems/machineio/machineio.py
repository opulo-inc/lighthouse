# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import Protocol, override

import pydantic
from serial import SerialException

from glimmer.common import logging
from glimmer.common.event_value import EventValue
from glimmer.common.events import Emitter, Event
from glimmer.common.pydantic import ExceptionAsStr

from .marlin import MarlinI2CIO, MarlinRS485IO
from .serial import PySerialTextIO, SerialGCodeIO
from .types import II2CIO, IRS485IO, IGCodeIO

log = logging.bind(prefix="machineio")


class MachineIOState(pydantic.BaseModel):
    connected: bool = False
    port: str | None = None
    error: ExceptionAsStr | None = None


class IMachineIO(Protocol):
    on_state_changed: Event[MachineIOState]
    on_connected: Event[str]
    on_disconnected: Event[Exception | None]

    def get_state(self) -> MachineIOState: ...
    def is_connected(self) -> bool: ...

    def gcodeio(self) -> IGCodeIO: ...
    def i2cio(self) -> II2CIO: ...
    def rs485io(self) -> IRS485IO: ...


class MachineIO(IMachineIO):
    def __init__(self):
        super().__init__()
        self._gcodeio: SerialGCodeIO = SerialGCodeIO()
        self._i2cio = MarlinI2CIO(self._gcodeio)
        self._rs485io = MarlinRS485IO(self._gcodeio)
        self._state = EventValue(MachineIOState())

        self.on_state_changed = self._state.on_changed
        self.on_connected, self._on_connected = Emitter[str].pair()
        self.on_disconnected, self._on_disconnected = Emitter[Exception | None].pair()

        self._gcodeio.on_connected(self._handle_gcodeio_connected)
        self._gcodeio.on_disconnected(self._handle_gcodeio_disconnected)

    def _handle_gcodeio_connected(self, port: str):
        state = self._state.get()
        state.connected = True
        state.port = port
        state.error = None
        self._state.set(state)

        log.success(f"connected to {port}")
        self._on_connected(port)

    def _handle_gcodeio_disconnected(self, error: Exception | None):
        state = self._state.get()
        state.connected = False
        state.error = error
        self._state.set(state)

        log.error(f"disconnected from {state.port}", error=error)
        self._on_disconnected(error)

    def _update_state(self, **kwargs):
        self._state.set(self._state.get().model_copy(update=kwargs))

    @override
    def get_state(self) -> MachineIOState:
        return self._state.get()

    @override
    def is_connected(self):
        return self._gcodeio.is_connected()

    @override
    def gcodeio(self) -> IGCodeIO:
        return self._gcodeio

    @override
    def rs485io(self) -> IRS485IO:
        return self._rs485io

    @override
    def i2cio(self) -> II2CIO:
        return self._i2cio

    def connect(
        self,
        *,
        port: str,
    ):
        if self._gcodeio.port_name() == port:
            logging.info(f"already connected to {port}, doing nothing")
            return True

        if self._gcodeio.is_connected():
            self._gcodeio.disconnect()

        log.info(f"connecting to {port}...")
        self._update_state(
            connected=False,
            error=None,
            port=port,
        )

        try:
            serialio = PySerialTextIO.open(port)
            self._gcodeio.connect(serialio)

        except (SerialException, OSError, RuntimeError) as error:
            log.error(f"could not connect to {port}", error=error)
            self._update_state(error=error)
            return False

        # gcodeio.on_connected will handle updating the state.

        return True

    def disconnect(self):
        self._gcodeio.disconnect()
        log.success("disconnected")
        # gcodeio.on_disconnected will handle updating the state.
