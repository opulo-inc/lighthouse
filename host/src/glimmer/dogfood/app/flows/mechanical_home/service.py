# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.events import Emitter
from glimmer.common.result import Err, Ok
from glimmer.dogfood.common.wizard.model import StepOutcome

from .machine import IMachine
from .model import Flow, State


@dataclass(kw_only=True, slots=True)
class Service:
    machine: Final[IMachine]

    on_changed: Final[Emitter[Flow]] = field(default_factory=Emitter, init=False, repr=False)
    on_done: Final[Emitter[Flow]] = field(default_factory=Emitter, init=False, repr=False)

    _flow: Flow = field(default_factory=Flow, init=False)

    def get(self) -> Flow:
        return self._flow

    @contextmanager
    def _mut(self) -> Generator[Flow]:
        flow = self.get()
        yield flow
        self.notify()

    def notify(self):
        self.on_changed.emit(self._flow)

    def reset(self):
        self._flow = Flow()
        self.notify()

    def start(self) -> Flow:
        with self._mut() as flow:
            is_homed = self.machine.is_mechanically_homed()

            flow.is_optional = is_homed

            if is_homed:
                flow.state = State.HOMED
                flow.home_result = Ok(None)
            else:
                self.prepare()

            return flow

    def prepare(self) -> Flow:
        with self._mut() as flow:
            flow.state = State.PREPARING
            # Once we start messing with the motors, skipping isn't possible.
            flow.is_optional = False

            self.notify()

            self.machine.prepare_for_mechanical_home()

            flow.state = flow.state.transition(
                State.PREPARING,
                State.PREPARED,
            )

            return flow

    def home(self) -> Flow:
        with self._mut() as flow:
            if flow.state == State.FAILED:
                self.prepare()

            flow.state = flow.state.transition(State.PREPARED, State.HOMING)
            flow.home_result = None
            self.notify()

            # This can take 30s or so.
            result = self.machine.mechanical_home()

            flow.state.assert_in(State.HOMING)
            flow.home_result = result
            match result:
                case Ok():
                    flow.state = State.HOMED
                case Err():
                    flow.state = State.FAILED

            return flow

    def confirm(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(
                State.HOMED,
                State.DONE,
                (self.machine.is_mechanically_homed(), "must be mechanically homed"),
            )
            flow.outcome = StepOutcome.COMPLETED

        self.on_done.emit(flow)

        return flow

    def skip(self) -> Flow:
        with self._mut() as flow:
            flow.state = flow.state.transition(
                State.HOMED,
                State.DONE,
                (flow.is_optional, "must be optional"),
            )
            flow.outcome = StepOutcome.SKIPPED

        self.on_done.emit(flow)

        return flow
