# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.dogfood.app.job.models import Feeder
from glimmer.dogfood.app.preflight.check_feeder.model import CheckFeeder
from glimmer.dogfood.framework.statemachine import StateEnum


class State(StateEnum):
    INITIAL = enum.auto()
    PREPARING = enum.auto()
    PREPARED = enum.auto()
    CHECKING = enum.auto()
    READY = enum.auto()
    DONE = enum.auto()


@dataclass(kw_only=True, slots=True)
class CheckFeeders(ChangeNotifier):
    checks: Final[Sequence[CheckFeeder]]
    state: State = field(init=False, default=State.INITIAL)
    was_skipped: bool = field(init=False, default=False)

    def __post_init__(self):
        if self.is_ready_for_flight:
            self.state = State.READY

        for check in self.checks:
            check.add_listener(self._handle_check_changed)

    @classmethod
    def create_from_feeders(cls, feeders: Iterable[Feeder]):
        return cls(
            checks=[CheckFeeder(feeder=feeder) for feeder in feeders],
        )

    @property
    def is_optional(self) -> bool:
        return all(check.is_optional for check in self.checks)

    @property
    def is_ready_for_flight(self) -> bool:
        return all(check.is_ready_for_flight for check in self.checks)

    @property
    def is_all_checks_done(self) -> bool:
        return all(check.is_done for check in self.checks)

    @property
    def is_checking(self) -> bool:
        return self.state == State.CHECKING

    @property
    def is_done(self) -> bool:
        return self.state == State.DONE

    @property
    def current_check(self) -> CheckFeeder | None:
        if not self.is_checking:
            return None

        for check in self.checks:
            if not check.is_done:
                return check

        return None

    def as_preparing(self):
        for check in self.checks:
            check.feeder.is_initialized = False

        self.state = State.PREPARING

    def as_prepared(self, present_feeders: Sequence[str]):
        present_feeders_set = set(present_feeders)
        for check in self.checks:
            if check.name in present_feeders_set:
                check.as_present()

        if self.is_optional:
            self.as_ready()
            return

        self.state = State.PREPARED

    def as_checking(self):
        self.state = State.CHECKING

    def as_ready(self):
        self.state = self.state.transition(
            ...,
            State.READY,
            (self.is_ready_for_flight, "feeders must be ready for flight"),
        )

    @notify_listeners
    def confirm(self):
        self.state = self.state.transition(
            State.READY,
            State.DONE,
        )

    @notify_listeners
    def skip(self):
        self.state = self.state.transition(
            State.READY,
            State.DONE,
            (self.is_optional, "must be optional"),
        )
        self.was_skipped = True

    def _handle_check_changed(self):
        if self.state == State.CHECKING and self.is_all_checks_done:
            self.as_ready()
            self.notify_listeners()
