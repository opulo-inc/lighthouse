# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""High-level interface for communicating over G-code."""

from typing import Protocol, override

import pydantic
from loglady import CapturedException

from glimmer.common.events import Emitter
from glimmer.common.simple_observable_state import Getter, SimpleObservableState, Updater
from glimmer.common.threading.promise import Promise


class GCodeIOState(pydantic.BaseModel):
    connected: bool = False
    port: str | None = None
    error: CapturedException | None = None


class IGCodeIO(Protocol):
    on_connected: Emitter[str]
    on_disconnected: Emitter[Exception | None]
    on_state_changed: Emitter[GCodeIOState]

    def state(self) -> GCodeIOState: ...

    def send(self, cmd: str) -> Promise[str]: ...

    def disconnect(self) -> None: ...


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
    _state: Getter[GCodeIOState]
    _update_state: Updater[GCodeIOState]

    def __init__(self):
        super().__init__()
        self.requests = []
        self.responses = []
        self.on_connected = Emitter()
        self.on_disconnected = Emitter()
        self._state, self._set_state, _, self.on_state_changed = SimpleObservableState.create(GCodeIOState())

    @override
    def state(self) -> GCodeIOState:
        return self._state()

    @override
    def send(self, cmd: str) -> Promise[str]:
        self.requests.append(cmd)
        p = Promise[str]()
        p.resolve(self.responses.pop(0))
        return p

    @override
    def disconnect(self) -> None:
        self._update_state(connected=False)
        self.on_disconnected.emit(None)
