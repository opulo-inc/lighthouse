# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec3, Vec3Like
from glimmer.dogfood.app.common.jogger import JoggerXYZ
from glimmer.dogfood.app.preflight.types import Feeder, PresentFeeder
from glimmer.dogfood.framework import action

from .base_step_activity import BaseStepActivity, WithSkip
from .check_feeders import CheckFeeder


@dataclass(slots=True, kw_only=True, frozen=True)
class State:
    state: CheckFeeder.State
    initial: Feeder
    present: PresentFeeder | None
    jogger: JoggerXYZ.Summary

    @classmethod
    def create(cls, model: CheckFeeder) -> State:
        return cls(
            state=model.state,
            initial=model.initial,
            present=model.present,
            jogger=model.jogger.summary,
        )


@dataclass(kw_only=True)
class CheckFeederActivity(WithSkip, BaseStepActivity):
    State = State

    check_feeder: CheckFeeder

    def __post_init__(self):
        self.check_feeder.add_listener(self.notify_listeners)

    @property
    @override
    def state(self) -> State:
        return State.create(self.check_feeder)

    @override
    def on_start(self):
        if self.check_feeder.required:
            self.run_action_next(self.start)

    @override
    def on_skip(self):
        self.check_feeder.skip()

    @action
    def start(self):
        self.check_feeder.start()
        if not self.check_feeder.required:
            self.run_action_next(self.confirm_present)

    @action
    def check_presence(self):
        self.check_feeder.check_presence()

    @action
    def confirm_present(self):
        self.check_feeder.confirm_present()

    @action
    def adjust_position(self, xyz: Vec3Like):
        self.check_feeder.adjust_position(Vec3(xyz))

    @action
    def confirm_position(self):
        self.check_feeder.confirm_position()
        self.complete_activity()
