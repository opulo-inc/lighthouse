# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Final, override

from glimmer.common.events import Emitter
from glimmer.common.statemachine import StateEnum
from glimmer.common.threading.looping import LoopingThread
from glimmer.dogfood.common.lifespan import SupportsLifespan

from .service import AdvanceResult, Service


class State(StateEnum):
    INITIAL = enum.auto()
    RUNNING = enum.auto()
    PAUSING = enum.auto()
    PAUSED = enum.auto()
    STOPPED = enum.auto()
    ERRORED = enum.auto()


@dataclass(kw_only=True, slots=True)
class Runner(SupportsLifespan):
    create_service: Final[Callable[[], Service]]

    state: State = field(init=False, default=State.INITIAL)

    on_advance: Final[Emitter[AdvanceResult]] = field(default_factory=Emitter, init=False, repr=False)
    on_state_change: Final[Emitter[State]] = field(default_factory=Emitter, init=False, repr=False)
    _worker: LoopingThread = field(init=False, repr=False)

    def __post_init__(self) -> None:
        self._worker = LoopingThread(
            fn=self._worker_loop,
            name_="flight-runner",
        )

    @override
    def lifespan(self):
        # Always start paused
        self._worker.pause()
        self._change_state(State.PAUSED)

        try:
            with self._worker:
                yield self
        finally:
            self._change_state(State.STOPPED)

    @property
    def service(self) -> Service:
        return self.create_service()

    def _change_state(self, new_state: State) -> None:
        old_state = self.state
        self.state = new_state
        if old_state != new_state:
            self.on_state_change.fire(self.state)

    def request_pause(self) -> None:
        self._worker.pause()
        self._change_state(State.PAUSING)
        # TODO: How to know when paused?

    def wait_paused(self):
        self._worker.pause()
        self._change_state(State.PAUSING)

        self._worker.wait_paused()
        self._change_state(State.PAUSED)

    def resume(self):
        self._worker.resume()
        self._change_state(State.RUNNING)

    def _worker_loop(self) -> None:
        result = self.service.advance()
        self.on_advance.fire(result)
