# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""High-level interface for communicating over G-code."""

from typing import Protocol, override

from glimmer.common.events import Emitter, Event
from glimmer.common.threading.promise import Promise


class IGCodeIO(Protocol):
    on_connected: Event[str]
    on_disconnected: Event[Exception | None]

    def is_connected(self) -> bool: ...
    def port_name(self) -> str | None: ...
    def send(self, cmd: str) -> Promise[str]: ...


class GCodeIOError(IOError):
    pass


class FatalError(GCodeIOError):
    pass


class CommandError(GCodeIOError):
    pass


class NotConnectedError(GCodeIOError):
    def __init__(self, *args):
        super().__init__("System is not connected", *args)


class GCodeIOStub(IGCodeIO):
    """A stub implementation of GCodeIO for tests"""

    requests: list[str]
    responses: list[str]

    def __init__(self):
        super().__init__()
        self.requests = []
        self.responses = []
        self.on_connected, self.notify_on_connected = Emitter.pair()
        self.on_disconnected, self.notify_on_disconnected = Emitter.pair()

    @override
    def is_connected(self) -> bool:
        return True

    @override
    def port_name(self) -> str | None:
        return "stub"

    @override
    def send(self, cmd: str) -> Promise[str]:
        self.requests.append(cmd)
        p = Promise[str]()
        p.resolve(self.responses.pop(0))
        return p
