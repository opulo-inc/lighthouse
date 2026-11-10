# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field

from glimmer.common.geometry import Vec3
from glimmer.common.result import is_ok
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

    MOVING_TO_INITIAL = enum.auto()
    """Moving the nozzle to the start position"""

    MOVED_TO_INITIAL = enum.auto()
    """Finished moving to the start position, ready to measure"""

    MEASURING_POSITION = enum.auto()
    """Performing a vision-assisted measurement of the camera's position"""

    POSITION_MEASURED = enum.auto()
    """Measured and pending operator confirmation"""

    POSITION_FAILED = enum.auto()
    """Measurement failed, awaiting operator action"""

    POSITION_MODIFIED = enum.auto()
    """Measurement failed, operator has changed the options, or jogged, awaiting operator action"""

    POSITION_CONFIRMED = enum.auto()
    """Operator has confirmed the position, ready to measure properties"""

    MEASURING_PIXELS_PER_MM = enum.auto()
    """Measuring pixels/mm"""

    PIXELS_PER_MM_MEASURED = enum.auto()
    """Measured pixels/mm and pending operator action"""

    PIXELS_PER_MM_FAILED = enum.auto()
    """pixels/mm could not be measured, pending operator action"""

    # TODO: Add additional steps to calibrate the workplane z / focal z difference.

    DONE = enum.auto()
    """Confirmed or skipped, if optional"""


POSITION_ADJUSTABLE_STATES = (
    State.POSITION_MEASURED,
    State.POSITION_MODIFIED,
    State.POSITION_FAILED,
)


@dataclass(kw_only=True)
class Flow:
    state: State = field(init=False, default=State.INITIAL)
    outcome: StepOutcome = field(init=False, default=StepOutcome.NOT_DONE)

    options: measurement.NozzleOptions = field(default_factory=measurement.NozzleOptions)

    initial_position: Vec3 = field(default_factory=Vec3)
    position: Vec3 = field(default_factory=Vec3)
    """Bottom position of the camera, Z is the focal Z"""

    initial_pixels_per_mm: float = field(default=1)
    pixels_per_mm: float = field(default=1)

    position_result: measurement.XYResult | None = field(init=False, default=None)
    pixels_per_mm_result: measurement.ScalarResult | None = field(init=False, default=None)

    @property
    def measured_position(self) -> None | Vec3:
        if not is_ok(self.position_result):
            return None
        return Vec3(self.position_result.value.value, self.position.z)
