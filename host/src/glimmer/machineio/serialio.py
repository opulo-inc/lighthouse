# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading
from io import TextIOBase, UnsupportedOperation
from queue import Empty, SimpleQueue
from typing import override


class ISerialTextIO(TextIOBase):
    """Text-based Serial I/O interface"""

    # Note: this doesn't inherit from typing.Protocol since it uses the TextIOBase class instead.

    @property
    def name(self) -> str:
        raise NotImplementedError

    def writeline(self, data: str) -> int:
        raise UnsupportedOperation()

    def cancel_read(self) -> None:
        raise UnsupportedOperation()

    @property
    def read_timeout(self) -> float | None:
        raise NotImplementedError

    @property
    def write_timeout(self) -> float | None:
        raise NotImplementedError


class SerialTextIOStub(ISerialTextIO):
    """Stub implementation of Serial I/O for testing."""

    def __init__(self, name="stub"):
        super().__init__()
        self._name = name
        self.responses = SimpleQueue()
        self.requests = []
        self.write_event = threading.Condition()
        self._closed = False

    @property
    @override
    def name(self) -> str:
        return self._name

    @property
    @override
    def read_timeout(self) -> float:
        return 0.01

    @override
    def cancel_read(self) -> None:
        self.responses.put(None)

    @override
    def close(self):
        self._closed = True
        self.responses.put(OSError("closed"))

    @property
    @override
    def closed(self):
        return self._closed

    @override
    def readline(self, __size: int = -1) -> str:
        if self.closed:
            raise OSError()
        try:
            resp = self.responses.get(timeout=self.read_timeout)
            if isinstance(resp, Exception):
                raise resp
            return resp  # noqa: TRY300
        except Empty:
            return ""

    @override
    def writeline(self, data: str) -> int:
        if self.closed:
            raise OSError()
        self.requests.append(data)
        with self.write_event:
            self.write_event.notify_all()
        return len(data)

    def wait_for_writer(self):
        with self.write_event:
            _ = self.write_event.wait()
