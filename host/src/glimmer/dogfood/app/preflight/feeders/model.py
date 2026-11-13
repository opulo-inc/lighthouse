# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field

from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.checks import BaseCheck
from glimmer.dogfood.common.wizard import StepOutcome


class State(StateEnum):
    INITIAL = enum.auto()

    OVERVIEW = enum.auto()
    """Overview of the feeders, shown before checking any individual feeder and shown to confirm before proceededing"""

    CHECKING_FEEDER = enum.auto()
    """Checking an individual feeder"""

    DONE = enum.auto()


@dataclass(kw_only=True)
class Flow(BaseCheck):
    state: State = field(init=False, default=State.INITIAL)
    outcome: StepOutcome = field(init=False, default=StepOutcome.NOT_DONE)
    current_feeder: str | None = field(init=False, default=None)
