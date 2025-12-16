# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Final, override

from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.job.models import Feeder
from glimmer.dogfood.app.preflight.check_feeder import CheckFeeder
from glimmer.dogfood.app.preflight.common.step_observer import IStepObserver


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
class CheckFeeders:
    check_feeders: Final[Sequence[CheckFeeder]]
    step_observer: IStepObserver | None = None

    state: State = field(init=False, default=State.INITIAL)
    was_skipped: bool = field(init=False, default=False)
    is_optional: bool = field(init=False, default=False)

    def __post_init__(self):
        if self.is_ready_for_flight:
            self.state = State.READY

        for check in self.check_feeders:
            check.step_observer = _CheckFeederStepObserver(parent=self, check=check)

    @classmethod
    def create(cls, feeders: Iterable[Feeder]):
        return cls(
            check_feeders=[CheckFeeder(feeder=feeder) for feeder in feeders],
        )

    @property
    def is_done(self) -> bool:
        return self.state == State.DONE

    @property
    def is_ready_for_flight(self) -> bool:
        return all(check.is_ready_for_flight for check in self.check_feeders)

    @property
    def is_all_checks_done(self) -> bool:
        return all(check.is_done for check in self.check_feeders)

    @property
    def is_checking(self) -> bool:
        return self.state == State.CHECKING

    @property
    def current_check_feeder(self) -> CheckFeeder | None:
        if not self.is_checking:
            return None

        for check in self.check_feeders:
            if not check.is_done:
                return check

        return None

    def start_preparing(self):
        for check in self.check_feeders:
            check.feeder.is_initialized = False

        self.state = State.PREPARING

    def finish_preparing(self, present_feeders: Sequence[str]):
        present_feeders_set = set(present_feeders)
        for check in self.check_feeders:
            if check.name in present_feeders_set:
                check.finish_checking_presence(is_present=True)

        self.is_optional = all(check.is_optional for check in self.check_feeders)

        if self.is_optional:
            self.finish_checking()
        else:
            self.start_checking()

    def start_checking(self):
        self.state = State.CHECKING
        # once checking starts, finishing this is no longer optional.
        self.is_optional = False

    def handle_check_feeder_cancelled(self, check_feeder: CheckFeeder):
        # TODO: Cancel self
        pass

    def handle_check_feeder_complete(self, check_feeder: CheckFeeder):
        if self.state == State.CHECKING and self.is_all_checks_done:
            self.finish_checking()

    def handle_check_feeder_skipped(self, check_feeder: CheckFeeder):
        self.handle_check_feeder_complete(check_feeder)

    def finish_checking(self):
        self.state = self.state.transition(
            ...,
            State.READY,
            (self.is_ready_for_flight, "feeders must be ready for flight"),
        )

    def confirm(self):
        self.state = self.state.transition(
            State.READY,
            State.DONE,
        )
        if self.step_observer:
            self.step_observer.on_complete()

    def skip(self):
        self.state = self.state.transition(
            State.READY,
            State.DONE,
            (self.is_optional, "must be optional"),
        )
        self.was_skipped = True
        if self.step_observer:
            self.step_observer.on_skip()


@dataclass(kw_only=True, slots=True, frozen=True)
class _CheckFeederStepObserver(IStepObserver):
    parent: CheckFeeders
    check: CheckFeeder

    @override
    def on_cancel(self):
        self.parent.handle_check_feeder_cancelled(self.check)

    @override
    def on_skip(self):
        self.parent.handle_check_feeder_skipped(self.check)

    @override
    def on_complete(self):
        self.parent.handle_check_feeder_complete(self.check)
