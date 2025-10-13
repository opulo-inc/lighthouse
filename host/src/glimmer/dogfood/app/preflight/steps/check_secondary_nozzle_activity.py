# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec2, Vec2Like
from glimmer.dogfood.app.common.jogger import JoggerXY
from glimmer.dogfood.app.preflight.steps.measure_nozzle_xy_workflow import (
    MeasureNozzleXYOptions,
    MeasureResult,
)
from glimmer.dogfood.app.preflight.types import NozzleXY, PendingNozzleXY
from glimmer.dogfood.framework import action

from .base_step_activity import BaseStepActivity, WithSkip
from .check_secondary_nozzle import CheckSecondaryNozzle


@dataclass(slots=True, kw_only=True, frozen=True)
class State:
    name: str
    state: CheckSecondaryNozzle.State
    initial: NozzleXY
    pending: PendingNozzleXY
    result: MeasureResult | None
    jogger: JoggerXY.Summary

    @classmethod
    def create(cls, model: CheckSecondaryNozzle) -> State:
        return cls(
            name=model.nozzle_name,
            state=model.state,
            initial=model.initial,
            pending=model.pending,
            result=model.result,
            jogger=model.jogger.summary,
        )


@dataclass(kw_only=True)
class CheckSecondaryNozzleActivity(WithSkip, BaseStepActivity):
    State = State

    check_nozzle: CheckSecondaryNozzle

    def __post_init__(self):
        self.check_nozzle.add_listener(self.notify_listeners)

    @property
    @override
    def state(self):
        return State.create(self.check_nozzle)

    @override
    def on_start(self):
        if self.check_nozzle.required:
            self.run_action(self.start)

    @override
    def on_skip(self):
        self.check_nozzle.skip()

    @action
    def start(self):
        self.check_nozzle.start()
        self.run_action(self.measure)

    @action
    def measure(self):
        self.check_nozzle.measure()

    @action
    def adjust_options(self, options: MeasureNozzleXYOptions):
        self.check_nozzle.adjust_options(options)

    @action
    def adjust_position(self, xy: Vec2Like):
        self.check_nozzle.adjust_position(Vec2(xy))

    @action
    def confirm(self):
        self.check_nozzle.confirm()
        self.complete_activity()
