# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import ClassVar, Literal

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
class Check(BaseCheck):
    NAME: ClassVar[str] = "review"

    state: State = field(init=False, default=State.INITIAL)

    item: ViewableItem | None = field(init=False, default=None)
    view: View | None = field(init=False, default=None)
    position: Vec3 | None = field(init=False, default=None)

    @property
    def is_viewing(self) -> bool:
        return self.state == State.VIEWING_ITEM

    def start(self):
        self.state.assert_in(State.INITIAL)
        self.state = State.READY

    def start_viewing(self, item: ViewableItem, view: View, position: Vec3 | None):
        self.state = self.state.transition(
            (State.READY, State.VIEWING_ITEM),
            State.VIEWING_ITEM,
        )

        self.item = item
        self.view = view
        self.position = position

    def stop_viewing(self):
        self.state = self.state.transition((State.READY, State.VIEWING_ITEM), State.READY)
        self.item = None
        self.view = None
        self.position = None

    def confirm(self):
        self.state = self.state.transition(State.READY, State.DONE)
        self.outcome = StepOutcome.COMPLETED
