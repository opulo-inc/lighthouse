# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import ClassVar

from glimmer.common.result import Err, Ok, Result
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.checks import BaseCheck, StepOutcome


class State(StateEnum):
    INITIAL = enum.auto()
    NOT_CONNECTED = enum.auto()
    CONNECTING = enum.auto()
    CONNECTED = enum.auto()
    DONE = enum.auto()


type ConnectionStatus = Result[str, Exception]


@dataclass(kw_only=True)
class Check(BaseCheck):
    NAME: ClassVar[str] = "machine_connection"

    state: State = field(init=False, default=State.INITIAL)
    port: str | None = field(default=None, init=False, repr=False)
    result: ConnectionStatus | None = field(default=None, init=False, repr=False)

    def start(
        self,
        *,
        port: str | None = None,
        status: ConnectionStatus | None = None,
    ):
        self.state.assert_in(State.INITIAL)

        self.port = port

        match status:
            case Ok():
                self.state = State.CONNECTED
                self.result = status
            case Err() | None:
                self.state = State.NOT_CONNECTED

    def start_connecting(self, port: str | None = None):
        self.state = self.state.transition((State.NOT_CONNECTED, State.CONNECTED), State.CONNECTING)
        self.port = port
        self.result = None

    def finish_connecting(self, *, result: ConnectionStatus):
        self.state.assert_in(State.CONNECTING)

        self.result = result

        match result:
            case Ok():
                self.state = State.CONNECTED
            case Err():
                self.state = State.NOT_CONNECTED

    def confirm(self):
        self.state = self.state.transition(
            State.CONNECTED,
            State.DONE,
        )

        self.outcome = StepOutcome.COMPLETED
