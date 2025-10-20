# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.dogfood.framework import BaseActivity

from . import preflight_sequence
from .preflight_sequence import PreflightSequence
from .steps import (
    CheckBoards,
    CheckBoardsActivity,
    CheckBottomCamera,
    CheckBottomCameraActivity,
    CheckFeeders,
    CheckFeedersActivity,
    CheckMechanicalHome,
    CheckMechanicalHomeActivity,
    CheckPrimaryNozzle,
    CheckPrimaryNozzleActivity,
    CheckSecondaryNozzle,
    CheckSecondaryNozzleActivity,
    CheckVisualHome,
    CheckVisualHomeActivity,
    ReviewPreflight,
    ReviewPreflightActivity,
    WithChild,
)


@dataclass(kw_only=True, slots=True, frozen=True)
class State:
    current_step: str | None
    steps: tuple[Step, ...]

    @classmethod
    def create(cls, model: PreflightSequence):
        current_step = model.current_step.name if model.current_step else None
        return cls(
            current_step=current_step,
            steps=tuple(Step.create(step) for step in model.steps.values()),
        )


@dataclass(kw_only=True, slots=True, frozen=True)
class Step:
    name: preflight_sequence.StepName
    state: preflight_sequence.StepState

    @classmethod
    def create(cls, step: preflight_sequence.Step):
        return cls(
            name=step.name,
            state=step.state,
        )


@dataclass(kw_only=True)
class PreflightActivity(WithChild, BaseActivity):
    preflight: PreflightSequence

    @property
    @override
    def state(self) -> State:
        return State.create(self.preflight)

    @override
    def on_resume(self) -> None:
        if self.was_child_cancelled:
            self.log.warn("preflight cancelled")
            self.context.pop_activity(value="cancelled, exiting activity")
            return

        next_step = self._advance()

        if self.preflight.completed:
            self.log.success("complete, exiting activity")
            self.context.pop_activity(value="completed")
            return

        self.log.info("still in progress, launching step")
        self.maybe_start_child(next_step)

    def _advance(self):
        step = self.preflight.step_once()

        if not step:
            return None

        match step.handler:
            case CheckMechanicalHome():
                return CheckMechanicalHomeActivity(check_mech_home=step.handler)
            case CheckVisualHome():
                return CheckVisualHomeActivity(check_home=step.handler)
            case CheckPrimaryNozzle():
                return CheckPrimaryNozzleActivity(check_nozzle=step.handler)
            case CheckBottomCamera():
                return CheckBottomCameraActivity(check_bottom_camera=step.handler)
            case CheckSecondaryNozzle():
                return CheckSecondaryNozzleActivity(check_nozzle=step.handler)
            case CheckFeeders():
                return CheckFeedersActivity(check_feeders=step.handler)
            case CheckBoards():
                return CheckBoardsActivity(check_boards=step.handler)
            case ReviewPreflight():
                return ReviewPreflightActivity(review_preflight=step.handler)
