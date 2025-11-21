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
    """Step hasn't started and hasn't populated any useful information yet"""

    PREPARING = enum.auto()
    """Initializing feeders, checking for feeder presence, and populating initial state of feeders"""

    CHECKING = enum.auto()
    """An individual feeder is being checked"""

    READY = enum.auto()
    """All feeders have been checked and are ready for operator confirmation"""

    DONE = enum.auto()


@dataclass(kw_only=True, slots=True)
class CheckFeeders(ChangeNotifier):
    checks: Final[Sequence[CheckFeeder]]
    state: State = field(init=False, default=State.INITIAL)
    was_skipped: bool = field(init=False, default=False)
    is_optional: bool = field(init=False, default=False)

    def __post_init__(self):
        if self.is_ready_for_flight:
            self.state = State.READY

        for check in self.checks:
            check.add_listener(self._handle_check_changed)

    def _handle_check_changed(self):
        self.handle_one_check_done()

    @classmethod
    def create_from_feeders(cls, feeders: Iterable[Feeder]):
        return cls(
            checks=[CheckFeeder(feeder=feeder) for feeder in feeders],
        )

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

    def start_preparing(self):
        for check in self.checks:
            check.feeder.is_initialized = False

        self.state = State.PREPARING

    def finish_preparing(self, present_feeders: Sequence[str]):
        present_feeders_set = set(present_feeders)
        for check in self.checks:
            if check.name in present_feeders_set:
                check.finish_checking_presence(is_present=True)

        self.is_optional = all(check.is_optional for check in self.checks)

        if self.is_optional:
            self.finish_checking()
        else:
            self.start_checking()

    def start_checking(self):
        self.state = State.CHECKING
        # once checking starts, finishing this is no longer optional.
        self.is_optional = False

    def handle_one_check_done(self):
        if self.state == State.CHECKING and self.is_all_checks_done:
            self.finish_checking()
            self.notify_listeners()

    def finish_checking(self):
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
