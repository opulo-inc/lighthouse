# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Iterable, Sequence
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.events import Emitter
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood2.app.job.models import Feeder
from glimmer.dogfood2.app.preflight.check_feeder import CheckFeeder
from glimmer.dogfood2.app.preflight.common.check_model import BaseCheckModel


class State(StateEnum):
    INITIAL = enum.auto()
    """Step hasn't started and hasn't populated any useful information yet"""

    PREPARING = enum.auto()
    """Checking for feeder presence and populating initial state of feeders"""

    CHECKING_FEEDERS = enum.auto()
    """Checking each individual feeder"""

    READY = enum.auto()
    """All feeders have been checked and are ready for operator confirmation"""

    DONE = enum.auto()


@dataclass(kw_only=True)
class CheckFeeders(BaseCheckModel):
    feeders: Sequence[Feeder] = field(init=False, default_factory=list)
    check_feeders: Sequence[CheckFeeder] = field(init=False, default_factory=list)
    state: State = field(init=False, default=State.INITIAL)
    is_optional: bool = field(init=False, default=False)

    on_check_feeder_complete: Final[Emitter[CheckFeeder]] = field(init=False, repr=False, default_factory=Emitter)

    @property
    def is_ready_for_flight(self) -> bool:
        return all(check.is_ready_for_flight for check in self.check_feeders)

    @property
    def is_all_checks_done(self) -> bool:
        return all(check.is_done for check in self.check_feeders)

    @property
    def is_checking(self) -> bool:
        return self.state == State.CHECKING_FEEDERS

    @property
    def current_check_feeder(self) -> CheckFeeder | None:
        if not self.is_checking:
            return None

        for check in self.check_feeders:
            if not check.is_done:
                return check

        return None

    # TODO: Should we have a separate state for this?
    def initialize(self, feeders: Iterable[Feeder]):
        self.feeders = list(feeders)
        self.check_feeders = [CheckFeeder(feeder=feeder) for feeder in self.feeders]

        for check in self.check_feeders:
            check.on_done.add_listener(self.handle_check_feeder_done)

        if self.is_ready_for_flight:
            self.state = State.READY

    def start_preparing(self, feeders: Iterable[Feeder]):
        for check in self.check_feeders:
            check.feeder.is_initialized = False

        self.state = State.PREPARING
        self.notify_started()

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
        self.state = State.CHECKING_FEEDERS
        # once checking starts, finishing this is no longer optional.
        self.is_optional = False

    def handle_check_feeder_done(self, check_feeder: CheckFeeder):
        if check_feeder.was_cancelled:
            self.cancel()
            return

        if check_feeder.was_completed:
            self.on_check_feeder_complete.fire(check_feeder)

        if self.state == State.CHECKING_FEEDERS and self.is_all_checks_done:
            self.finish_checking()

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

        self.notify_completed()

    def skip(self):
        self.state = self.state.transition(
            State.READY,
            State.DONE,
            (self.is_optional, "must be optional"),
        )

        self.notify_skipped()
