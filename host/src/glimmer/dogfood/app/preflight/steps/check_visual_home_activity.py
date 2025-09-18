# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec2, Vec2Like
from glimmer.dogfood.app.common.jogger import JoggerXY
from glimmer.dogfood.app.preflight.types import MeasureFiducialOptions, PendingVisualHome
from glimmer.dogfood.framework import action

from .base_step_activity import BaseStepActivity, WithSkip
from .check_visual_home import (
    CheckVisualHome,
    MeasureResult,
)


@dataclass(slots=True, kw_only=True, frozen=True)
class State:
    state: CheckVisualHome.State
    pending: PendingVisualHome
    result: MeasureResult | None
    jogger: JoggerXY.Summary

    @classmethod
    def create(cls, model: CheckVisualHome) -> State:
        return cls(
            state=model.state,
            pending=model.pending,
            result=model.result,
            jogger=model.jogger.summary,
        )


@dataclass(kw_only=True)
class CheckVisualHomeActivity(WithSkip, BaseStepActivity):
    State = State

    check_home: CheckVisualHome

    def __post_init__(self):
        self.check_home.add_listener(self.notify_listeners)

    @property
    @override
    def state(self) -> State:
        return State.create(self.check_home)

    @override
    def on_start(self):
        if self.check_home.required:
            self.run_action_next(self.prepare)

    @override
    def on_skip(self):
        self.check_home.skip()

    @action
    def prepare(self):
        self.check_home.prepare()
        self.run_action_next(self.measure)

    @action
    def measure(self):
        self.check_home.measure()

    @action
    def adjust_options(self, options: MeasureFiducialOptions):
        self.check_home.adjust_options(options)

    @action
    def adjust_position(self, xy: Vec2Like):
        self.check_home.adjust_position(Vec2(xy))

    @action
    def confirm(self):
        self.check_home.confirm()
        self.complete_activity()
