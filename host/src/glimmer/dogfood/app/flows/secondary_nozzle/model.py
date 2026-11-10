# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Final

from glimmer.common.geometry import Vec3
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.checks import StepOutcome, measurement


class State(StateEnum):
    INITIAL = enum.auto()
    """Not yet started"""

    STARTED = enum.auto()
    """Waiting on operator to either:
        - skip altogether, if optional
        - move to start location, if not
    """

    MOVING_TO_REFERENCE = enum.auto()
    """Moving the nozzle to the reference position"""

    MOVED_TO_REFERENCE = enum.auto()
    """Finished moving to reference position, ready to measure"""

    MEASURING = enum.auto()
    """Performing a vision-assisted measurement"""

    MEASURED = enum.auto()
    """Measured and pending operator confirmation"""

    FAILED = enum.auto()
    """Measurement failed, pending operator action."""

    MODIFIED = enum.auto()
    """Measurement failed, operator has changed the options, or jogged, awaiting operator action"""

    DONE = enum.auto()
    """Confirmed or skipped, if optional"""


ADJUSTABLE_STATES: Final = (State.MEASURED, State.MODIFIED, State.FAILED)


@dataclass(kw_only=True, slots=True)
class Flow:
    state: State = field(init=False, default=State.INITIAL)
    outcome: StepOutcome = field(init=False, default=StepOutcome.NOT_DONE)

    name: str = "secondary"
    options: measurement.NozzleOptions = field(default_factory=measurement.NozzleOptions)

    reference_position: Vec3 = Vec3()
    """The position of the reference marker - typically, the bottom camera position at focal z"""

    initial_offset: Vec3 = Vec3()
    """The initial nozzle offset"""

    position: Vec3 = Vec3()
    """The current position of the head of the machine - not the nozzle"""

    was_manual: bool = field(init=False, default=False)
    result: measurement.XYResult | None = field(init=False, default=None)

    @property
    def offset(self) -> Vec3:
        return self.reference_position - self.position

    @property
    def initial_position(self) -> Vec3:
        return self.reference_position - self.initial_offset
