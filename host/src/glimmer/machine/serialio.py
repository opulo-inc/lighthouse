# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Utilities for working with PySerial."""

from io import TextIOBase
from typing import override

import serial


def open(  # noqa: A001
    port_name: str,
    /,
    *args,
    encoding="utf-8",
    newline="\n",
    read_timeout: float = 10,
    write_timeout: float = 10,
    **kwargs,
) -> "SerialTextIO":
    """Opens the given serial port, returns a SerialTextIO instance for
    communication.
    """
    binaryio = serial.Serial(
        port_name,
        *args,
        timeout=read_timeout,
        write_timeout=write_timeout,
        **kwargs,
    )
    return SerialTextIO(binaryio, encoding=encoding, newline=newline)


class SerialTextIO(TextIOBase):
    """Wraps a PySerial port for text I/O

    Used instead of io.TextIOWrapper for performance and consistency, since
    TextIOWrapper along with BufferedRWPair can introduce odd delays when
    using readline.
    """

    def __init__(self, io: serial.Serial, encoding="utf-8", newline="\n"):
        super().__init__()
        self._encoding = encoding
        self.io = io
        self.newline = newline

    @property
    @override
    def encoding(self) -> str:  # pyright: ignore[reportIncompatibleVariableOverride]
        return self._encoding

    @property
    def read_timeout(self) -> float | None:
        return self.io.timeout

    @read_timeout.setter
    def read_timeout(self, timeout: float | None):
        self.io.timeout = timeout

    @property
    def write_timeout(self) -> float | None:
        return self.io.write_timeout

    @write_timeout.setter
    def write_timeout(self, timeout: float | None):
        self.io.write_timeout = timeout

    @override
    def write(self, data: str) -> int:
        res = self.io.write(data.encode(self.encoding))
        return res if res is not None else 0

    def writeline(self, data: str) -> int | None:
        return self.write(data + self.newline)

    @override
    def readline(self, size=-1) -> str:
        return self.io.readline(size).decode(self.encoding)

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
