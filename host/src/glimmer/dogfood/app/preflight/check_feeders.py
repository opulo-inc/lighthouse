# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Mapping
from dataclasses import dataclass, field
from typing import Protocol, override

from glimmer.common.change_notifier import ChangeNotifier, notify_listeners
from glimmer.dogfood.framework import StateEnum

from .check_feeder import CheckFeeder, Feeder


class IProvider(CheckFeeder.IProvider, Protocol):
    def initialize_feeders(self) -> None: ...
    def must_check_feeders(self) -> bool: ...
    def get_feeders(self) -> Mapping[str, Feeder]: ...


class State(StateEnum):
    INITIAL = enum.auto()
    PREPARING = enum.auto()
    PREPARED = enum.auto()
    CHECKING = enum.auto()
    SKIPPED = enum.auto()
    COMPLETED = enum.auto()


@dataclass
class CheckFeeders(ChangeNotifier):
    State = State

    provider: IProvider

    state: State = field(init=False, default=State.INITIAL)
    feeders: Mapping[str, Feeder] = field(init=False, default_factory=dict)
    confirmed_feeders: dict[str, Feeder] = field(init=False, default_factory=dict)

    check_feeder_steps: Mapping[str, CheckFeeder] = field(init=False, default_factory=dict)

    def __post_init__(self):
        self.feeders = self.provider.get_feeders()

    @property
    def required(self) -> bool:
        return self.provider.must_check_feeders()

    @property
    def completed(self) -> bool:
        return self.state in (State.COMPLETED, State.SKIPPED)

    @property
    def skipped(self) -> bool:
        return self.state == State.SKIPPED

    @notify_listeners
    def skip(self):
        self.state = self.state.transition(
            State.INITIAL,
            State.SKIPPED,
            (self.required is False, "required"),
        )

    @property
    def checking(self) -> bool:
        return self.state == State.CHECKING

    @notify_listeners
    def prepare(self):
        self.state = self.state.transition(State.INITIAL, State.PREPARING)
        self.notify_listeners()

        self.provider.initialize_feeders()

        # Refresh the list of feeders, since initialize_feeders() will update the presence state.
        self.feeders = self.provider.get_feeders()

        self.state = self.state.transition(State.PREPARING, State.PREPARED)

    @notify_listeners
    def start(self):
        self.state = self.state.transition(State.PREPARED, State.CHECKING)

        provider = _CheckFeederProvider(host=self)

        self.check_feeder_steps = {
            name: CheckFeeder(
                provider=provider,
                initial=feeder,
            )
            for name, feeder in self.feeders.items()
        }

    @property
    def current_check_feeder_step(self) -> None | CheckFeeder:
        if self.state != State.CHECKING:
            return None

        for check in self.check_feeder_steps.values():
            if not check.completed:
                return check

        return None

    @notify_listeners
    def confirm_feeder(self, feeder: Feeder):
        self.state.assert_in(State.CHECKING)

        assert feeder.is_ready, "confirmed feeder must be ready"

        self.provider.confirm_feeder(feeder)

        self.confirmed_feeders[feeder.name] = feeder

        if self.all_feeders_confirmed:
            self.state = self.state.transition(State.CHECKING, State.COMPLETED)

    @property
    def all_feeders_confirmed(self) -> bool:
        return set(self.feeders.keys()) == set(self.confirmed_feeders.keys())


@dataclass(kw_only=True, frozen=True, slots=True)
class _CheckFeederProvider(CheckFeeder.IProvider):
    host: CheckFeeders

    @override
    def confirm_feeder(self, feeder: Feeder):
        return self.host.confirm_feeder(feeder)

    @override
    def fallback_feeder_pick_location(self):
        return self.host.provider.fallback_feeder_pick_location()

    @override
    def create_nozzle_xyz_robot(self, nozzle):
        return self.host.provider.create_nozzle_xyz_robot(nozzle)

    @override
    def check_feeder_present(self, feeder):
        return self.host.provider.check_feeder_present(feeder)
