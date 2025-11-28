# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections import ChainMap
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field
from typing import Protocol, cast

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.preflight.types import (
    ConfirmedFeeder,
    ConfirmedFeeders,
    Feeder,
    Feeders,
    PendingFeeders,
    PresentFeeder,
)

from .check_feeder import CheckFeeder


class IProvider(CheckFeeder.IProvider, Protocol):
    def initialize_feeders(self) -> Sequence[str]: ...


class IRepository(Protocol):
    def save_confirmed_feeders(self, feeders: ConfirmedFeeders): ...


class State(StateEnum):
    INITIAL = enum.auto()
    PREPARING = enum.auto()
    PREPARED = enum.auto()
    CHECKING = enum.auto()
    SKIPPED = enum.auto()
    COMPLETED = enum.auto()


@dataclass(kw_only=True)
class CheckFeeders(ChangeNotifier):
    State = State

    provider: IProvider = field(repr=False)
    repository: IRepository | None = field(default=None, repr=False)

    # NOTE: Presently this step is always required, but it is possible to make this optional if the initial `Feeders`
    # tracked already initialized feeders.
    required: bool = True

    initial: Feeders = field(repr=False)

    state: State = field(default=State.INITIAL, init=False)
    pending: PendingFeeders = field(init=False, repr=False)
    confirmed: ConfirmedFeeders | None = field(default=None, init=False, repr=False)

    checks: Mapping[str, CheckFeeder] = field(default_factory=dict, init=False, repr=False)

    def __post_init__(self):
        self.pending = self.initial.as_pending()

    @property
    def completed(self) -> bool:
        return self.state in (State.COMPLETED, State.SKIPPED)

    @property
    def skipped(self) -> bool:
        return self.state == State.SKIPPED

    @property
    def feeders(self) -> Mapping[str, Feeder | PresentFeeder | ConfirmedFeeder]:
        confirmed = cast(dict, self.confirmed.feeders if self.confirmed else {})
        present = cast(dict, self.pending.present_feeders)
        initial = cast(dict, self.initial.feeders)
        return ChainMap(confirmed, present, initial)

    @notify_listeners
    def skip(self):
        self.state = self.state.transition(
            State.INITIAL,
            State.SKIPPED,
            (self.required is False, "required"),
        )
        self._finish()

    @property
    def checking(self) -> bool:
        return self.state == State.CHECKING

    @notify_listeners
    def prepare(self):
        self.state = self.state.transition(State.INITIAL, State.PREPARING)
        self.notify_listeners()

        present_feeders = self.provider.initialize_feeders()

        self.pending = self.pending.with_feeders_present(present_feeders)
        self.confirmed = None

        self.state = self.state.transition(State.PREPARING, State.PREPARED)

    @notify_listeners
    def start(self):
        self.state = self.state.transition(State.PREPARED, State.CHECKING)

        present_feeders = self.pending.present_feeders

        self.checks = {
            name: CheckFeeder(
                provider=self.provider,
                repository=self,
                initial=feeder,
                present=present_feeders.get(feeder.name, None),
            )
            for name, feeder in self.initial.feeders.items()
        }

    @property
    def current_check_feeder_step(self) -> None | CheckFeeder:
        if self.state != State.CHECKING:
            return None

        for check in self.checks.values():
            if not check.completed:
                return check

        return None

    @notify_listeners
    def save_confirmed_feeder(self, feeder: ConfirmedFeeder):
        self.state.assert_in(State.CHECKING)

        self.pending = self.pending.add_confirmed_feeder(feeder)

        if self.pending.has_confirmed_all_feeders:
            self.state = self.state.transition(State.CHECKING, State.COMPLETED)
            self._finish()

    def _finish(self):
        self.confirmed = self.pending.as_confirmed()
        if self.repository is not None:
            self.repository.save_confirmed_feeders(self.confirmed)
