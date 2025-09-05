# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, override

from glimmer.dogfood.framework import BaseActivity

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
from .preflight import Preflight
from .preflight import Step as PreflightStep
from .review_preflight import ReviewPreflight
from .review_preflight_activity import ReviewPreflightActivity


@dataclass(kw_only=True, slots=True, frozen=True)
class State:
    current_step: str | None
    steps: tuple[Step, ...]

    @classmethod
    def create(cls, model: Preflight):
        current_step = model.current_step_name

        return cls(
            current_step=current_step,
            steps=tuple(
                (
                    Step.create(
                        step,
                        name=name,
                        current_step_name=current_step,
                    )
                    for name, step in model.steps.items()
                )
            ),
        )


type StepState = Literal["not_started", "skipped", "completed", "in_progress"]


@dataclass(kw_only=True, slots=True, frozen=True)
class Step:
    name: str
    state: StepState

    @classmethod
    def create(cls, model: PreflightStep, *, name: str, current_step_name: str | None = None):
        if name == current_step_name:
            state = "in_progress"
        elif model.completed:
            state = "completed"
        elif getattr(model, "skipped", False):
            state = "skipped"
        else:
            state = "not_started"

        return cls(
            name=name,
            state=state,
        )


@dataclass(kw_only=True)
class PreflightActivity(WithChild, BaseActivity):
    preflight: Preflight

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

        self.maybe_start_child(self._next_step_activity())

    def _next_step_activity(self):
        match step := self.preflight.current_step:
            case CheckMechanicalHome():
                return CheckMechanicalHomeActivity(check_mech_home=step)
            case CheckVisualHome():
                return CheckVisualHomeActivity(check_home=step)
            case CheckPrimaryNozzle():
                return CheckPrimaryNozzleActivity(check_nozzle=step)
            case CheckBottomCamera():
                return CheckBottomCameraActivity(check_bottom_camera=step)
            case CheckSecondaryNozzle():
                return CheckSecondaryNozzleActivity(check_nozzle=step)
            case CheckFeeders():
                return CheckFeedersActivity(check_feeders=step)
            case CheckBoards():
                return CheckBoardsActivity(check_boards=step)
            case ReviewPreflight():
                return ReviewPreflightActivity(review_preflight=step)
            case _:
                return None
