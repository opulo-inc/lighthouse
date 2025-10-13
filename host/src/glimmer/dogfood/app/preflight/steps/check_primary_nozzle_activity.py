# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.common.geometry import Vec3, Vec3Like
from glimmer.dogfood.app.common.jogger import JoggerXYZ
from glimmer.dogfood.app.preflight.types import NozzleXYZ, PendingNozzleXYZ
from glimmer.dogfood.framework import action

from .base_step_activity import BaseStepActivity, WithSkip
from .check_primary_nozzle import CheckPrimaryNozzle


@dataclass(slots=True, kw_only=True, frozen=True)
class State:
    name: str
    state: CheckPrimaryNozzle.State
    initial: NozzleXYZ
    pending: PendingNozzleXYZ
    jogger: JoggerXYZ.Summary

    @classmethod
    def create(cls, model: CheckPrimaryNozzle) -> State:
        return cls(
            name=model.nozzle_name,
            state=model.state,
            initial=model.initial,
            pending=model.pending,
            jogger=model.jogger.summary,
        )


@dataclass(kw_only=True)
class CheckPrimaryNozzleActivity(WithSkip, BaseStepActivity):
    State = State

    check_nozzle: CheckPrimaryNozzle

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

    @action
    def adjust_position(self, xyz: Vec3Like):
        self.check_nozzle.adjust_position(Vec3(xyz))

    @action
    def confirm(self):
        self.check_nozzle.confirm()
        self.complete_activity()
