# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading
from typing import override

from glimmer.common.events import Emitter
from glimmer.common.threading.promise import Promise
from glimmer.subsystems.machineio.types.gcodeio import IGCodeIO, NotConnectedError
from glimmer.subsystems.machineio.types.serialio import ISerialTextIO

from .gcodeio_connection import SerialGCodeIOConnection


class SerialGCodeIO(IGCodeIO):
    """Implementation of GCode I/O over serial.

    Given a serial port, it handles creating a connection, managing connection threads, and ferrying requests and
    responses.

    Note: `on_connected()` and `on_disconnected()` will be called from different threads. Make sure your callbacks are
    thread-safe.
    """

    def __init__(self):
        super().__init__()
        self.on_connected, self._on_connected = Emitter[str].pair()
        self.on_disconnected, self._on_disconnected = Emitter[Exception | None].pair()
        self._connected = False
        self._serialio: ISerialTextIO | None = None
        self._connection: SerialGCodeIOConnection | None = None
        self._lock = threading.Lock()

    @override
    def is_connected(self) -> bool:
        return self._connected

    @override
    def port_name(self) -> str | None:
        return self._serialio.name if self._serialio is not None else None

    @override
    def send(self, cmd: str) -> Promise[str]:
        if self._connection is None or not self._connected:
            return Promise.from_error(NotConnectedError())
        return self._connection.send(cmd)

    def connect(self, serial: ISerialTextIO):
        if self.is_connected():
            self.disconnect()

        self._serialio = serial

        self._connection = SerialGCodeIOConnection(self._serialio)
        self._connection.start()
        self._connection.promise.add_settled_callback(self._handle_connection_settled)

        self._connected = True
        self._on_connected(serial.name)

    def disconnect(self, reason: Exception | None = None):
        if self._lock.locked():
            return

        with self._lock:
            was_connected = self._connected
            self._connected = False

            if self._connection:
                self._connection.stop()
                self._connection = None

            if self._serialio:
                self._serialio.close()
                self._serialio = None

        if was_connected:
            self._on_disconnected(reason)

    def _handle_connection_settled(self, promise: Promise):
        # Note: this callback is invoked on one of the gcodeio threads.
        # If this was invoked from a stale connection instance, ignore it.
        if self._connection is None or promise is not self._connection.promise:
            return

        self._connection = None

        self.disconnect(promise.error)
