# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import ClassVar

from loglady import CapturedException

from glimmer.common.result import Ok, Result
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.checks import BaseCheck, StepOutcome


class State(StateEnum):
    INITIAL = enum.auto()
    NOT_CONNECTED = enum.auto()  # At least one camera is not connected
    CONNECTING = enum.auto()  # At least one camera is connecting
    CONNECTED = enum.auto()  # Both cameras connected
    DONE = enum.auto()


type ConnectionStatus = Result[str, Exception | CapturedException]


@dataclass(kw_only=True)
class Check(BaseCheck):
    NAME: ClassVar[str] = "camera_connection"

    state: State = field(init=False, default=State.INITIAL)

    top_device: str | None = field(default=None, init=False, repr=False)
    top_status: ConnectionStatus | None = field(default=None, init=False, repr=False)
    bottom_device: str | None = field(default=None, init=False, repr=False)
    bottom_status: ConnectionStatus | None = field(default=None, init=False, repr=False)

    def start(
        self,
        *,
        top_device: str | None = None,
        top_status: ConnectionStatus | None = None,
        bottom_device: str | None = None,
        bottom_status: ConnectionStatus | None = None,
    ):
        self.state.assert_in(State.INITIAL)

        self.top_device = top_device
        self.top_status = top_status
        self.bottom_device = bottom_device
        self.bottom_status = bottom_status

        self._try_connected()

    def start_connecting(self, top_device: str | None = None, bottom_device: str | None = None):
        self.state = self.state.transition((State.NOT_CONNECTED, State.CONNECTED), State.CONNECTING)
        self.top_device = top_device
        self.top_status = None
        self.bottom_device = bottom_device
        self.bottom_status = None

    def finish_connecting(self, *, top_status: ConnectionStatus, bottom_status: ConnectionStatus):
        self.state.assert_in(State.CONNECTING)
        self.top_status = top_status
        self.bottom_status = bottom_status
        self._try_connected()

    def _try_connected(self):
        match (self.top_status, self.bottom_status):
            case Ok(), Ok():
                self.state = State.CONNECTED
            case _:
                self.state = State.NOT_CONNECTED

    def confirm(self):
        self.state = self.state.transition(
            State.CONNECTED,
            State.DONE,
        )

        self.outcome = StepOutcome.COMPLETED
