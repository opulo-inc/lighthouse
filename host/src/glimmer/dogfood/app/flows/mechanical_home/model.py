# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field

from glimmer.common.result import Result
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.checks import StepOutcome


class State(StateEnum):
    INITIAL = enum.auto()
    """Step not started"""

    PREPARING = enum.auto()
    """Disabling stepper motors and preparing to home"""

    PREPARED = enum.auto()
    """Stepper motors off, ready for operator to start homing"""

    HOMING = enum.auto()
    """Homing in progress"""

    FAILED = enum.auto()
    """An error occurred while homing"""

    HOMED = enum.auto()
    """Homing complete (or previously done), pending operator confirmation"""

    DONE = enum.auto()
    """Confirmed or skipped, if optional"""


type HomeResult = Result[None]


@dataclass(kw_only=True, slots=True)
class Flow:
    is_optional: bool = field(default=False, init=False)
    state: State = field(init=False, default=State.INITIAL)
    home_result: HomeResult | None = field(default=None, init=False, repr=False)
    outcome: StepOutcome = field(init=False, default=StepOutcome.NOT_DONE)
