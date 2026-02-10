# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import contextlib
import os
import pty
import selectors
import termios
import tty
import warnings
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass
from typing import override

from .serialio import ISerialTextIO


@dataclass(kw_only=True, frozen=True)
class VirtualSerialPort:
    server_fd: int
    client_fd: int
    server_io: VirtualSerialPortIO

    def __post_init__(self):
        tty.setraw(self.server_fd, termios.TCSANOW)
        tty.setraw(self.client_fd, termios.TCSANOW)

    @property
    def client_tty(self) -> str:
        return os.ttyname(self.client_fd)

    @classmethod
    @contextmanager
    def create(cls, read_timeout: float | None = 1) -> Generator[VirtualSerialPort]:
        port = cls._create(read_timeout=read_timeout)
        try:
            yield port
        finally:
            port.close()

    @classmethod
    def _create(cls, read_timeout: float | None = 1):
        server_fd, client_fd = pty.openpty()
        io = VirtualSerialPortIO(server_fd, read_timeout=read_timeout)
        inst = cls(server_fd=server_fd, client_fd=client_fd, server_io=io)
        return inst

    def close(self):
        with contextlib.suppress(OSError):
            self.server_io.close()
        # explicitly close the server fd as well. at this point, nothing else should be referencing it.
        with contextlib.suppress(OSError):
            os.close(self.server_fd)


class VirtualSerialPortIO(ISerialTextIO):
    """Implementation of Serial I/O using file descriptors and `selectors`, used for interacting with virtual serial
    ports created using ptys."""

    def __init__(self, fd: int, *, read_timeout: float | None = 1):
        super().__init__()
        self.fd: int = fd
        tty.setraw(self.fd, termios.TCSANOW)
        self._encoding: str = "utf-8"
        self._read_timeout: float | None = read_timeout
        self._selector = selectors.DefaultSelector()
        self._selector.register(self.fd, selectors.EVENT_READ)

    @override
    def __del__(self):
        if not self.closed:
            warnings.warn(
                f"{self.__class__.__name__}:{id(self)} was not explicitly closed. Since pty file descriptor numbers can be re-used, this is bad!",
                stacklevel=1,
            )
        super().__del__()

    @property
    @override
    def name(self) -> str:
        return f"virtual({self.fd})"

    @property
    @override
    def encoding(self) -> str:  # pyright: ignore[reportIncompatibleVariableOverride]
        return self._encoding

    @property
    @override
    def read_timeout(self) -> float | None:
        return self._read_timeout

    @read_timeout.setter
    def read_timeout(self, timeout: float | None):
        self._read_timeout = timeout

    def _wait_for_read(self):
        events = self._selector.select(timeout=self.read_timeout)
        if events:
            return True

        msg = f"no data available before timeout of {self.read_timeout}s"
        raise TimeoutError(msg)

    @override
    def readline(self, __size: int = -1) -> str:
        self._checkClosed()
        self._wait_for_read()
        buf = bytearray()

        while True:
            b = os.read(self.fd, 1)
            if b in (b"\n", b"\r"):
                break
            buf += b

        return buf.decode("utf-8")

    @override
    def write(self, data: str) -> int:
        self._checkClosed()
        count = os.write(self.fd, data.encode(self.encoding))
        self.flush()
        return count

    @override
    def writeline(self, data: str) -> int:
        return self.write(f"{data}\n")

    @override
    def flush(self):
        self._checkClosed()

    @override
    def close(self):
        if self.closed:
            return
        # If this fails to flush/close, it's likely because the fd was already closed. Ignore that, it's fine.
        with contextlib.suppress(OSError):
            super().close()
            os.close(self.fd)

    @override
    def readable(self) -> bool:
        return True

    @override
    def writable(self) -> bool:
        return True
