# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import ClassVar, Final, Literal

from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood2.app.job import Feeder, Fiducial, Job, Placement
from glimmer.dogfood2.app.preflight import check


class State(StateEnum):
    INITIAL = enum.auto()
    """Step hasn't started"""

    READY = enum.auto()
    """Awaiting operator comfirmation to begin flight or cancel"""

    VIEWING_ITEM = enum.auto()
    """The operator has moved the nozzle/camera to one of the items"""

    DONE = enum.auto()


type ViewableItem = Feeder | Fiducial | Placement | Literal["visual_home"] | Literal["bottom_camera"]
type ViewableItemKey = (
    Literal["visual_home"]
    | Literal["bottom_camera"]
    | tuple[Literal["feeder"], str]
    | tuple[Literal["fiducial"], str, str]
    | tuple[Literal["placement"], str, str]
)

type ItemView = Literal["head"] | tuple[Literal["nozzle"], str]


@dataclass(kw_only=True, frozen=True, slots=True)
class CalibrationInfo:
    visual_home_position: Vec2 = Vec2()
    bottom_camera_position: Vec3 = Vec3()
    bottom_camera_pixels_per_mm: float = 0
    primary_nozzle_offset: Vec3 = Vec3()
    secondary_nozzle_offset: Vec3 = Vec3()
    workplane_z: float = 0


@dataclass(kw_only=True)
class Check(check.Check):
    NAME: ClassVar[str] = "review"

    job: Final[Job]
    calibration_info: CalibrationInfo = field(default_factory=CalibrationInfo)

    state: State = field(init=False, default=State.INITIAL)
    current_item: ViewableItem | None = field(init=False, default=None)
    current_view: ItemView | None = field(init=False, default=None)

    @property
    def is_viewing_item(self) -> bool:
        return self.state == State.VIEWING_ITEM

    def start(self, calibration_info: CalibrationInfo | None):
        self.state.assert_in(State.INITIAL)

        if calibration_info:
            self.calibration_info = calibration_info

        self.state = State.READY

    def start_viewing_item(self, item: ViewableItem | ViewableItemKey, view: ItemView) -> tuple[ViewableItem, ItemView]:
        self.state = self.state.transition((State.READY, State.VIEWING_ITEM), State.VIEWING_ITEM)
        self.current_item = self.resolve_item(item)
        self.current_view = view
        return (self.current_item, self.current_view)

    @property
    def current_item_key(self) -> ViewableItemKey | None:
        match self.current_item:
            case Feeder() as feeder:
                return ("feeder", feeder.name)
            case Fiducial() as fiducial:
                return ("fiducial", fiducial.board.name, fiducial.name)
            case Placement() as placement:
                return ("placement", placement.board.name, placement.name)
            case _ as key:
                return key

    def resolve_item(self, item: ViewableItem | ViewableItemKey):
        match item:
            case ["feeder", feeder_name]:
                return self.job.feeders[feeder_name]
            case ["fiducial", board_name, fiducial_name]:
                return self.job.boards[board_name].fiducials[fiducial_name]
            case ["placement", board_name, placement_name]:
                return self.job.boards[board_name].placements[placement_name]
            case _:
                return item

    def stop_viewing_item(self):
        self.state = self.state.transition((State.READY, State.VIEWING_ITEM), State.READY)
        self.current_item = None
        self.current_view = None

    def confirm(self):
        self.state = self.state.transition(State.READY, State.DONE)
        self.outcome = check.Outcome.COMPLETED
