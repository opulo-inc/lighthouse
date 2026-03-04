# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import ClassVar, Final, Literal

from glimmer.common.geometry import Vec2, Vec3
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.app.job import Feeder, Fiducial, Job, Placement
from glimmer.dogfood.app.preflight import check

# TODO: Eventually this should be provided via settings.
PLACEMENT_Z_CLEARANCE = 1.0


class State(StateEnum):
    INITIAL = enum.auto()
    """Step hasn't started"""

    READY = enum.auto()
    """Awaiting operator comfirmation to begin flight or cancel"""

    VIEWING_ITEM = enum.auto()
    """The operator has moved the nozzle/camera to one of the items"""

    DONE = enum.auto()


type ViewableItem = Feeder | Fiducial | Placement | Literal["visual_home"] | Literal["bottom_camera"]
type View = Literal["head", "nozzle", "left", "right"]

type ViewableItemAndView = tuple[ViewableItem, View]
type ViewableItemKey = (
    tuple[Literal["visual_home"], View]
    | tuple[Literal["bottom_camera"], View]
    | tuple[Literal["feeder"], str, View]
    | tuple[Literal["fiducial"], str, str, View]
    | tuple[Literal["placement"], str, str, View]
)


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
    current_view: View | None = field(init=False, default=None)
    current_position: Vec3 | None = field(init=False, default=None)

    @property
    def is_viewing(self) -> bool:
        return self.state == State.VIEWING_ITEM

    def start(self, calibration_info: CalibrationInfo | None):
        self.state.assert_in(State.INITIAL)

        if calibration_info:
            self.calibration_info = calibration_info

        self.state = State.READY

    def start_viewing(self, key: ViewableItemKey | ViewableItemAndView) -> tuple[ViewableItem, View, Vec3 | None]:
        item, view = self.resolve_key(key)
        self.state = self.state.transition((State.READY, State.VIEWING_ITEM), State.VIEWING_ITEM)
        self.current_item = item
        self.current_view = view
        self.current_position = self.item_position(item)
        return self.current_item, self.current_view, self.current_position

    def resolve_key(self, key: ViewableItemKey | ViewableItemAndView) -> ViewableItemAndView:
        match key:
            case ("visual_home" as item, view):
                pass
            case ("bottom_camera" as item, view):
                pass
            case ("feeder", feeder_name, view):
                item = self.job.feeders[feeder_name]
            case ("fiducial", board_name, fiducial_name, view):
                item = self.job.boards[board_name].fiducials[fiducial_name]
            case ("placement", board_name, placement_name, view):
                item = self.job.boards[board_name].placements[placement_name]
            case (item, view):
                pass

        return item, view

    @property
    def current_key(self) -> ViewableItemKey | None:
        match (self.current_item, self.current_view):
            case (_, None):
                return None
            case (None, _):
                return None
            case ("visual_home" as item, view):
                return (item, view)
            case ("bottom_camera" as item, view):
                return (item, view)
            case (Feeder() as feeder, view):
                return ("feeder", feeder.name, view)
            case (Fiducial() as fiducial, view):
                return ("fiducial", fiducial.board.name, fiducial.name, view)
            case (Placement() as placement, view):
                return ("placement", placement.board.name, placement.name, view)

    def item_position(self, item: ViewableItem) -> Vec3 | None:
        cal_info = self.calibration_info
        match item:
            case "visual_home":
                return Vec3(cal_info.visual_home_position, cal_info.workplane_z)
            case "bottom_camera":
                return cal_info.bottom_camera_position
            case Feeder() as feeder:
                return feeder.pick_position
            case Fiducial() as fiducial:
                xy = fiducial.confirmed_position or fiducial.pose.world_position
                z = cal_info.workplane_z
                return Vec3(xy, z)
            case Placement() as placement:
                xy = placement.pose.world_position
                z = cal_info.workplane_z + PLACEMENT_Z_CLEARANCE
                return Vec3(xy, z)

    def item_default_nozzle(self, item: ViewableItem) -> str:
        match item:
            case Feeder() as feeder:
                return feeder.nozzle
            case Placement() as placement:
                return placement.nozzle or "left"
            case _:
                return "left"

    def stop_viewing(self):
        self.state = self.state.transition((State.READY, State.VIEWING_ITEM), State.READY)
        self.current_item = None
        self.current_view = None

    def confirm(self):
        self.state = self.state.transition(State.READY, State.DONE)
        self.outcome = check.Outcome.COMPLETED
