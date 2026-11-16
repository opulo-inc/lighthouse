# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field

from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.common.wizard import StepOutcome


class State(StateEnum):
    INITIAL = enum.auto()
    """Initial state"""

    STARTED = enum.auto()
    """Waiting for the operator to start moving to the initial position"""

    SET_XY = enum.auto()
    """Waiting for the operator to set the initial XY position"""

    SET_XYZ = enum.auto()
    """Waiting for the operator to set the final XYZ position"""

    SET_CONFIG = enum.auto()
    """Waiting for the operator to set/confirm pick position, part, and feed options"""

    REVIEW = enum.auto()
    """Ready for confirmation"""

    DONE = enum.auto()
    """Confirmed, skipped, or cancelled (see Outcome)"""


@dataclass(kw_only=True, slots=True)
class Flow:
    feeder_name: str
    state: State = field(default=State.INITIAL)
    outcome: StepOutcome = field(default=StepOutcome.NOT_DONE)
