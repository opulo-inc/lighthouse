# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""High-level interface for communicating over G-code."""

from typing import Protocol, override

import pydantic

from glimmer.common.events import Emitter, Event
from glimmer.common.pydantic_ext import ExceptionAsStr
from glimmer.common.simple_observable_state import SimpleObservableState
from glimmer.common.threading.promise import Promise


class GCodeIOState(pydantic.BaseModel):
    connected: bool = False
    port: str | None = None
    error: ExceptionAsStr | None = None


class IGCodeIO(Protocol):
    on_connected: Event[str]
    on_disconnected: Event[Exception | None]
    on_state_changed: Event[GCodeIOState]

    def state(self) -> GCodeIOState: ...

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
        self.state, _, _, self.on_state_changed = SimpleObservableState.create(GCodeIOState())

    @override
    def send(self, cmd: str) -> Promise[str]:
        self.requests.append(cmd)
        p = Promise[str]()
        p.resolve(self.responses.pop(0))
        return p
