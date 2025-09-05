# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import override

from glimmer.dogfood.framework import IActivity, action

from ._base_step_activity import BaseStepActivity, WithChild, WithSkip
from .check_feeder_activity import CheckFeederActivity
from .check_feeders import CheckFeeders, Feeder


@dataclass(slots=True, kw_only=True, frozen=True)
class State:
    state: CheckFeeders.State
    feeders: Mapping[str, Feeder]

    @classmethod
    def create(cls, model: CheckFeeders) -> State:
        return cls(
            state=model.state,
            feeders=model.feeders,
        )


@dataclass(kw_only=True)
class CheckFeedersActivity(WithSkip, WithChild, BaseStepActivity):
    check_feeders: CheckFeeders

    @property
    @override
    def state(self):
        return State.create(self.check_feeders)

    @override
    def on_start(self):
        if self.check_feeders.required:
            self.run_action_next(self.prepare)

    @override
    def on_resume(self) -> None:
        if self.propagate_cancel():
            return

        if self.check_feeders.completed:
            self.complete_activity()
            return

        if self.check_feeders.checking:
            self.maybe_start_child(self._next_step_activity())

    @override
    def on_skip(self):
        self.check_feeders.skip()

    @action
    def prepare(self):
        self.check_feeders.prepare()
        self.run_action_next(self.start)

    @action
    def start(self):
        self.check_feeders.start()
        self.maybe_start_child(self._next_step_activity())

    def _next_step_activity(self) -> IActivity | None:
        check_feeder = self.check_feeders.current_check_feeder_step

        if check_feeder is None:
            return None

        return CheckFeederActivity(check_feeder=check_feeder)
