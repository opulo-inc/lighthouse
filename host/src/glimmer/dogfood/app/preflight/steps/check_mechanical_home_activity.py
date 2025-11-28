# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.result import Result
from glimmer.dogfood.framework import action

from .base_step_activity import BaseStepActivity, WithSkip
from .check_mechanical_home import CheckMechanicalHome


@dataclass(slots=True, kw_only=True, frozen=True)
class State:
    state: CheckMechanicalHome.State
    result: Result[None] | None

    @classmethod
    def create(cls, model: CheckMechanicalHome) -> State:
        return cls(
            state=model.state,
            result=model.result,
        )


@dataclass(kw_only=True)
class CheckMechanicalHomeActivity(WithSkip, BaseStepActivity):
    State = State

    check_mech_home: CheckMechanicalHome

    def __post_init__(self):
        self.check_mech_home.add_listener(self.notify_listeners)

    @property
    @override
    def state(self) -> State:
        return State.create(self.check_mech_home)

    @override
    def on_start(self):
        if self.check_mech_home.required:
            self.run_action(self.prepare)

    @override
    def on_skip(self):
        self.check_mech_home.skip()

    @action
    def prepare(self):
        self.check_mech_home.prepare()

    @action
    def home(self):
        self.check_mech_home.home()

    @action
    def confirm(self):
        self.check_mech_home.confirm()
        self.complete_activity()
