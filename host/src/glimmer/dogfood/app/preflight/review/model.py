# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Final, Literal

from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.job import Feeder, Fiducial, Job, Placement
from glimmer.dogfood.app.preflight.common.step_observer import IStepObserver


class State(StateEnum):
    INITIAL = enum.auto()
    """Step hasn't started"""

    READY = enum.auto()
    """Awaiting operator comfirmation to begin flight or cancel"""

    VIEWING_ITEM = enum.auto()
    """The operator has moved the nozzle/camera to one of the items"""

    DONE = enum.auto()


type ViewableItem = Feeder | Fiducial | Placement | Literal["reference"]
type ItemView = Literal["head"] | tuple[Literal["nozzle"], str]


@dataclass(kw_only=True, slots=True)
class Review:
    job: Final[Job]

    step_observer: IStepObserver | None = None

    state: State = field(init=False, default=State.INITIAL)

    current_item: ViewableItem | None = field(init=False, default=None)
    current_view: ItemView | None = field(init=False, default=None)

    @property
    def is_viewing_item(self) -> bool:
        return self.state == State.VIEWING_ITEM

    def start(self):
        self.state = State.READY

    def start_viewing_item(self, item: ViewableItem, view: ItemView):
        self.state = self.state.transition((State.READY, State.VIEWING_ITEM), State.VIEWING_ITEM)
        self.current_item = item
        self.current_view = view

    def stop_viewing_item(self):
        self.state = self.state.transition((State.READY, State.VIEWING_ITEM), State.READY)
        self.current_item = None
        self.current_view = None

    def confirm(self):
        self.state = self.state.transition(State.READY, State.DONE)

        if self.step_observer:
            self.step_observer.on_complete()
