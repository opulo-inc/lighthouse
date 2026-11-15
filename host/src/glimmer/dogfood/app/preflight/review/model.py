# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Literal

from glimmer.common.geometry import Vec3
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.checks import BaseCheck, StepOutcome


class State(StateEnum):
    INITIAL = enum.auto()
    """Step hasn't started"""

    READY = enum.auto()
    """Awaiting operator comfirmation to begin flight or cancel"""

    VIEWING_ITEM = enum.auto()
    """The operator has moved the nozzle/camera to one of the items"""

    DONE = enum.auto()


type View = Literal["head", "left", "right"]

type ViewableItem = (
    Literal["visual_home", "bottom_camera"]
    | tuple[Literal["feeder"], str]
    | tuple[Literal["fiducial"], str, str]
    | tuple[Literal["placement"], str, str]
)


@dataclass(kw_only=True)
class Flow(BaseCheck):
    state: State = field(init=False, default=State.INITIAL)
    outcome: StepOutcome = field(init=False, default=StepOutcome.NOT_DONE)

    item: ViewableItem | None = field(init=False, default=None)
    view: View | None = field(init=False, default=None)
    position: Vec3 | None = field(init=False, default=None)
