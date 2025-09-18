# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec2, Vec2Like
from glimmer.dogfood.app.common.jogger import JoggerXY
from glimmer.dogfood.app.preflight.steps.measure_fiducial_workflow import (
    MeasureFiducialWorkflow,
    MeasureResult,
)
from glimmer.dogfood.app.preflight.types import Board, MeasureFiducialOptions, PendingFiducial
from glimmer.dogfood.framework import action

from .base_step_activity import BaseStepActivity
from .check_board import (
    CheckBoard,
)


@dataclass(slots=True, kw_only=True, frozen=True)
class State:
    state: MeasureFiducialWorkflow.State
    pending: PendingFiducial
    result: MeasureResult | None
    jogger: JoggerXY.Summary
    board: Board


@dataclass(kw_only=True)
class CheckBoardFiducialActivity(BaseStepActivity):
    State = State

    check_board: CheckBoard
    check_fiducial: MeasureFiducialWorkflow

    def __post_init__(self):
        self.check_fiducial.add_listener(self.notify_listeners)

    @property
    @override
    def state(self) -> State:
        return State(
            state=self.check_fiducial.state,
            pending=self.check_fiducial.pending,
            result=self.check_fiducial.result,
            jogger=self.check_fiducial.jogger.summary,
            board=self.check_board.initial,
        )

    @override
    def on_start(self):
        self.run_action_next(self.prepare)

    @action
    def prepare(self):
        self.check_fiducial.prepare()
        self.run_action_next(self.measure)

    @action
    def measure(self):
        self.check_fiducial.measure()

    @action
    def adjust_options(self, options: MeasureFiducialOptions):
        self.check_fiducial.adjust_options(options)

    @action
    def adjust_position(self, xy: Vec2Like):
        self.check_fiducial.adjust_position(Vec2(xy))

    @action
    def confirm(self):
        self.check_fiducial.confirm()
        self.complete_activity()
