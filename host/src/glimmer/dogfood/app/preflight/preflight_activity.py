# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.dogfood.framework import BaseActivity

from . import preflight_sequence
from ._base_step_activity import WithChild
from .check_boards import CheckBoards
from .check_boards_activity import CheckBoardsActivity
from .check_bottom_camera import CheckBottomCamera
from .check_bottom_camera_activity import CheckBottomCameraActivity
from .check_feeders import CheckFeeders
from .check_feeders_activity import CheckFeedersActivity
from .check_mechanical_home import CheckMechanicalHome
from .check_mechanical_home_activity import CheckMechanicalHomeActivity
from .check_primary_nozzle import CheckPrimaryNozzle
from .check_primary_nozzle_activity import CheckPrimaryNozzleActivity
from .check_secondary_nozzle import CheckSecondaryNozzle
from .check_secondary_nozzle_activity import CheckSecondaryNozzleActivity
from .check_visual_home import CheckVisualHome
from .check_visual_home_activity import CheckVisualHomeActivity
from .preflight_sequence import PreflightSequence
from .review_preflight import ReviewPreflight
from .review_preflight_activity import ReviewPreflightActivity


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
        if self.propagate_cancel():
            return

        if self.preflight.completed:
            self.context.log.success("preflight complete")
            # TODO: Handle preflight complete
            # self.navigator.pop(value="completed")
            return

        self.maybe_start_child(self._advance())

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
