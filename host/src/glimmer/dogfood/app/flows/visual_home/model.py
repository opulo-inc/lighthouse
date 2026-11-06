# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field

from glimmer.common.geometry import Vec2
from glimmer.common.result import is_ok
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.checks import StepOutcome, measurement


class State(StateEnum):
    INITIAL = enum.auto()
    """Not yet started"""

    STARTED = enum.auto()
    """Waiting on operator to either:
        - skip altogether, if optional
        - begin measurement, if not
    """

    MOVING_TO_INITIAL = enum.auto()
    """Moving the head to the rough visual home position"""

    MOVED_TO_INITIAL = enum.auto()
    """Moved to start position, ready to start measuring"""

    MEASURING = enum.auto()
    """Performing a vision-assisted measurement"""

    MEASURED = enum.auto()
    """Measured and pending operator confirmation"""

    FAILED = enum.auto()
    """Measurement failed"""

    MODIFIED = enum.auto()
    """Operator has changed position or options"""

    DONE = enum.auto()
    """Confirmed or skipped, if optional"""


ADJUSTABLE_STATES = (State.MEASURED, State.MODIFIED, State.FAILED)

type HomeResult = measurement.XYResult


@dataclass(kw_only=True, slots=True)
class Flow:
    initial_position: Vec2 = Vec2()
    position: Vec2 = Vec2()

    options: measurement.FiducialOptions = field(default_factory=measurement.FiducialOptions)

    is_optional: bool = field(default=False, init=False)
    was_manual: bool = field(default=False, init=False)
    state: State = field(init=False, default=State.INITIAL)
    home_result: HomeResult | None = field(init=False, default=None)

    outcome: StepOutcome = field(init=False, default=StepOutcome.NOT_DONE)

    @property
    def measured_position(self) -> Vec2 | None:
        if not is_ok(self.home_result):
            return None
        return self.home_result.value.value
