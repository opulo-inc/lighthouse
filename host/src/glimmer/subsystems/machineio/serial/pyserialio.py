# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Implementation of SerialTextIO using PySerial"""

from typing import override

import serial

from glimmer.subsystems.machineio.types.serialio import ISerialTextIO


class PySerialTextIO(ISerialTextIO):
    """Wraps a PySerial port for text I/O

    Used instead of io.TextIOWrapper for performance and consistency, since
    TextIOWrapper along with BufferedRWPair can introduce odd delays when
    using readline.
    """

    @classmethod
    def open(
        cls,
        port_name: str,
        /,
        *args,
        encoding="utf-8",
        newline="\n",
        read_timeout: float = 1,
        write_timeout: float = 5,
        **kwargs,
    ):
        """Opens the given serial port, returns a `PySerialTextIO` instance for communication."""
        binaryio = serial.Serial(
            port_name,
            *args,
            timeout=read_timeout,
            write_timeout=write_timeout,
            **kwargs,
        )
        return PySerialTextIO(binaryio, encoding=encoding, newline=newline)

    def __init__(self, io: serial.Serial, encoding="utf-8", newline="\n"):
        super().__init__()
        self._encoding = encoding
        self.io = io
        self.newline = newline

    @property
    @override
    def name(self) -> str:
        assert self.io.port is not None
        return self.io.port

    @property
    @override
    def encoding(self) -> str:  # pyright: ignore[reportIncompatibleVariableOverride]
        return self._encoding

    @property
    @override
    def read_timeout(self) -> float | None:
        return self.io.timeout

    @read_timeout.setter
    def read_timeout(self, timeout: float | None):
        self.io.timeout = timeout

    @property
    @override
    def write_timeout(self) -> float | None:
        return self.io.write_timeout

    @write_timeout.setter
    def write_timeout(self, timeout: float | None):
        self.io.write_timeout = timeout

    @override
    def write(self, data: str) -> int:
        res = self.io.write(data.encode(self.encoding))
        return res if res is not None else 0

    @override
    def writeline(self, data: str) -> int:
        return self.write(data + self.newline)

    @override
    def readline(self, size=-1) -> str:
        return self.io.readline(size).decode(self.encoding)

    @override
    def cancel_read(self) -> None:
        return self.io.cancel_read()

    @override
    def flush(self):
        self.io.flush()

    @override
    def close(self):
        self.io.close()

    @property
    @override
    def closed(self):
        return self.io.closed

    @override
    def readable(self) -> bool:
        return self.io.readable()

    @override
    def writable(self) -> bool:
        return self.io.writable()
