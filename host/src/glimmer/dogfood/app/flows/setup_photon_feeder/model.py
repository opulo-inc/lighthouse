# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field

from glimmer.common.statemachine import StateEnum


class Outcome(StateEnum):
    NOT_DONE = enum.auto()
    COMPLETED = enum.auto()
    CANCELLED = enum.auto()


class State(StateEnum):
    INITIAL = enum.auto()
    """Initial state"""

    SET_ADDRESS = enum.auto()
    """Waiting for the operator to assign a slot/address"""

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
    outcome: Outcome = field(default=Outcome.NOT_DONE)
