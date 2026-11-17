# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading
from typing import override

from loglady import CapturedException
from serial import SerialException

from glimmer.common import logging
from glimmer.common.events import Emitter
from glimmer.common.simple_observable_state import SimpleObservableState
from glimmer.common.threading.promise import Promise

from .gcodeio import FatalError, GCodeIOState, IGCodeIO, NotConnectedError
from .pyserial_list_devices import SerialDeviceInfo, list_devices
from .pyserialio import PySerialTextIO
from .serial_gcodeio_connection import SerialGCodeIOConnection
from .serialio import ISerialTextIO


class SerialGCodeIO(IGCodeIO):
    """Implementation of GCode I/O over serial using PySerial.

    Given a serial port, it handles creating a connection, managing connection threads, and ferrying requests and
    responses.

    Note: `on_disconnected()` callbacks can be called by one of the background threads. Make sure your callbacks are
    thread-safe.
    """

    @classmethod
    def list_devices(cls) -> list[SerialDeviceInfo]:
        return list_devices()

    def __init__(self):
        super().__init__()
        self._log = logging.named("gcodeio")
        self._connected = False
        self._serialio: ISerialTextIO | None = None
        self._connection: SerialGCodeIOConnection | None = None
        self._lock = threading.Lock()

        self.state, _, self._update_state, self.on_state_changed = SimpleObservableState.create(GCodeIOState())

        self.on_connected = Emitter[str]()
        self.on_disconnected = Emitter[Exception | None]()

    @override
    def send(self, cmd: str) -> Promise[str]:
        if self._connection is None or not self._connected:
            return Promise.from_error(NotConnectedError())
        return self._connection.send(cmd)

    def connected(self) -> bool:
        return self._connected

    def connect_to_port(self, port: str):
        if self._connected:
            if self.state().port == port:
                self._log.info(f"already connected to {port}, doing nothing")
                return

            self.disconnect()

        self._log.info(f"connecting to {port}...")

        try:
            serialio = PySerialTextIO.open(port)
            self.connect_to_io(serialio)

        except (SerialException, OSError, RuntimeError) as err:
            self._log.error(f"could not connect to {port}", error=err)
            self._update_state(connected=False, port=port, error=CapturedException.create(err))
            msg = f"could not connected to {port}"
            raise FatalError(msg) from err

    def connect_to_io(self, serial: ISerialTextIO):
        if self._connected:
            self.disconnect()

        self._serialio = serial

        self._connection = SerialGCodeIOConnection(self._serialio)
        self._connection.start()
        self._connection.promise.add_settled_callback(self._handle_connection_settled)

        self._log.success(f"connected to port {serial.name}")
        self._connected = True
        self._update_state(connected=self._connected, port=self._serialio.name, error=None)
        self.on_connected.emit(serial.name)

    @override
    def disconnect(self, reason: Exception | None = None):
        if self._lock.locked():
            return

        with self._lock:
            was_connected = self._connected
            self._connected = False
            self._update_state(
                connected=self._connected,
                error=CapturedException.create(reason),
            )

            if self._connection:
                self._connection.stop()
                self._connection = None

            if self._serialio:
                self._serialio.close()
                self._serialio = None

        if was_connected:
            self.on_disconnected.emit(reason)

    def _handle_connection_settled(self, promise: Promise):
        # Note: this callback is invoked on one of the gcodeio threads.
        # If this was invoked from a stale connection instance, ignore it.
        if self._connection is None or promise is not self._connection.promise:
            return

        self._connection = None

        self.disconnect(promise.error)
