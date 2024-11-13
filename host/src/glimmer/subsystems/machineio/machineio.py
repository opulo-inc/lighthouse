# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import Protocol, override

import pydantic
from serial import SerialException

from glimmer.common import logging
from glimmer.common.event_value import EventValue
from glimmer.common.events import Emitter, Event
from glimmer.common.threading.promise import Promise

from . import _pyserial_serialio
from ._marlin_i2cio import MarlinI2CIO
from ._marlin_rs485io import MarlinRS485IO
from ._serial_gcodeio import SerialGCodeIO
from .gcodeio import AbstractGCodeIO
from .i2cio import AbstractI2CIO
from .rs485io import AbstractRS485IO
from .serialio import AbstractSerialTextIO

log = logging.bind(prefix="machineio")


class MachineIOState(pydantic.BaseModel):
    connected: bool = False
    port: str | None = None
    error: str | None = None


class IMachineIO(Protocol):
    on_state_changed: Event[MachineIOState]
    on_connected: Event[str]
    on_disconnected: Event[str | None]

    def get_state(self) -> MachineIOState: ...
    def is_connected(self) -> bool: ...
    def gcodeio(self) -> AbstractGCodeIO | None: ...
    def i2cio(self) -> AbstractI2CIO | None: ...
    def rs485io(self) -> AbstractRS485IO | None: ...


class MachineIO(IMachineIO):
    def __init__(self):
        super().__init__()
        self._serialio: AbstractSerialTextIO | None = None
        self._gcodeio: SerialGCodeIO | None = None
        self._rs485io: MarlinRS485IO | None = None
        self._i2cio: MarlinI2CIO | None = None
        self._state = EventValue(MachineIOState())
        self.on_state_changed = self._state.on_changed
        self._on_connected = Emitter[str]()
        self.on_connected = self._on_connected.event
        self._on_disconnected = Emitter[str | None]()
        self.on_disconnected = self._on_disconnected.event

    def update_state(self, **kwargs):
        state = self._state.get()
        is_connected = self.is_connected()
        did_connect = state.connected is False and is_connected is True
        did_disconnect = state.connected is True and is_connected is False

        new_state = state.model_copy(update=dict(connected=is_connected, **kwargs))
        self._state.set(new_state)

        if did_connect and new_state.port is not None:
            log.success(f"connected to {new_state.port}")
            self._on_connected.fire(new_state.port)

        if did_disconnect:
            log.error(f"disconnected from {new_state.port}", error=new_state.error)
            self._on_disconnected.fire(new_state.error)

    @override
    def get_state(self) -> MachineIOState:
        return self._state.get()

    @override
    def is_connected(self):
        return self._gcodeio is not None and not self._gcodeio.stopped

    @override
    def gcodeio(self) -> AbstractGCodeIO | None:
        return self._gcodeio

    @override
    def rs485io(self) -> AbstractRS485IO | None:
        return self._rs485io

    @override
    def i2cio(self) -> AbstractI2CIO | None:
        return self._i2cio

    def _handle_gcodeio_result(self, promise: Promise):
        # If this was invoked from a stale gcodeio instance, ignore it.
        if self._gcodeio is None or promise is not self._gcodeio.promise:
            return

        if promise.rejected:
            self.update_state(error=str(promise.error))
        else:
            self.update_state()

    def connect(
        self,
        *,
        port: str | None,
    ):
        if port is None:
            if self.is_connected():
                self.disconnect()
            self.update_state()
            return False

        if self.is_connected():
            assert self._serialio is not None

            if self._serialio.name == port:
                logging.info(f"already connected to {port}, doing nothing")
                self.update_state()
                return True

            self.disconnect()

        log.info(f"connecting to {port}...")
        self.update_state(port=port, error=None)

        try:
            self._serialio = _pyserial_serialio.open(port)
            self._gcodeio = SerialGCodeIO(self._serialio)
            self._gcodeio.promise.add_settled_callback(self._handle_gcodeio_result)
            self._gcodeio.start()

        except (SerialException, OSError, RuntimeError) as error:
            log.error(f"could not connect to {port}", error=error)
            self.update_state(error=str(error))
            return False

        self._i2cio = MarlinI2CIO(self._gcodeio)
        self._rs485io = MarlinRS485IO(self._gcodeio)

        log.success(f"connected to {port}")
        self.update_state(error=None)

        return True

    def disconnect(self):
        did_disconnect = False

        if self._gcodeio:
            self._gcodeio.stop()
            self._gcodeio = None
            self._i2cio = None
            self._rs485io = None
            did_disconnect = True

        if self._serialio:
            self._serialio.close()
            self._serialio = None
            did_disconnect = True

        if did_disconnect:
            log.success("disconnected")
            self.update_state()

    def send(self, command: str) -> str:
        gcodeio = self.gcodeio()
        if gcodeio is None:
            msg = "Not connected"
            raise RuntimeError(msg)
        return gcodeio.send(command).result()
