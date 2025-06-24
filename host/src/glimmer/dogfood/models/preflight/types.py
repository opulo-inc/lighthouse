# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal, Protocol

from glimmer.common.canvas2d import IImageBitmap, SupportsToImage
from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.core.workflow import HandlerAction, IAction
from glimmer.dogfood.models import prompt
from glimmer.dogfood.models.job import Job
from glimmer.dogfood.models.photon_feeders import PhotonFeeders
from glimmer.pnp.board_pose import BoardPose
from glimmer.pnp.pnp import PickAndPlace

InvalidAnswerError = prompt.InvalidAnswerError
PromptState = prompt.State
Prompt = prompt.Prompt
IPrompt = prompt.IPrompt


class IProvider(Protocol):
    job: Job
    feeders: PhotonFeeders
    pnp: PickAndPlace
    set_vision_snapshot: Callable[[IImageBitmap | SupportsToImage], None]
    initialize_feeders: Callable[[], None]


@dataclass(kw_only=True, frozen=True)
class Provider(IProvider):
    job: Job
    feeders: PhotonFeeders
    pnp: PickAndPlace
    set_vision_snapshot: Callable[[IImageBitmap | SupportsToImage], None]
    initialize_feeders: Callable[[], None]


type Action = HandlerAction | IAction


@dataclass(kw_only=True)
class State:
    completed: bool = False
    cancelled: bool = False

    action: Action | None = None
    prompt: PromptState = field(default_factory=PromptState)

    # Progression
    progression: Progression = field(default_factory=lambda: Progression())

    # Common step state
    jogger: Jogger | None = None
    measurement: Measurement | None = None

    # Step-specific state
    check_nozzles: CheckNozzlesState = field(default_factory=lambda: CheckNozzlesState())
    check_feeders: CheckFeedersState = field(default_factory=lambda: CheckFeedersState())
    check_boards: CheckBoardsState = field(default_factory=lambda: CheckBoardsState())


type ProgressionStatus = Literal["not_run", "pending", "complete", "skipped"]


@dataclass(kw_only=True)
class Progression:
    check_mechanical_home: ProgressionStatus = field(default="not_run")
    check_visual_home: ProgressionStatus = field(default="not_run")
    check_nozzles: ProgressionStatus = field(default="not_run")
    check_feeders: ProgressionStatus = field(default="not_run")
    check_boards: ProgressionStatus = field(default="not_run")
    check_flight: ProgressionStatus = field(default="not_run")


type CameraName = Literal["top", "bottom"]


@dataclass(kw_only=True)
class Measurement:
    camera: CameraName
    position: Vec2
    error: str | None = None
    has_image: bool = False


type NozzleName = Literal["left", "right"]
type JoggerName = Literal["left", "right", "head"]
type JoggerAxes = Literal["xy", "xyz"]


@dataclass(kw_only=True)
class Jogger:
    name: JoggerName
    axes: JoggerAxes | None = None
    was_jogged: bool = False

    @classmethod
    def create_head_xy(cls):
        return cls(name="head", axes="xy")

    @classmethod
    def create_nozzle_xy(cls, nozzle: NozzleName):
        return cls(name=nozzle, axes="xy")

    @classmethod
    def create_nozzle_xyz(cls, nozzle: NozzleName):
        return cls(name=nozzle, axes="xyz")


@dataclass(kw_only=True)
class CheckNozzlesState:
    nozzles: dict[NozzleName, NozzleToCheck] = field(default_factory=dict)
    nozzle: NozzleToCheck | None = None


@dataclass(kw_only=True)
class NozzleToCheck:
    name: NozzleName
    offset: Vec2 | None = None
    was_checked: bool = False


@dataclass(kw_only=True)
class CheckFeedersState:
    feeders: dict[str, FeederToCheck] = field(default_factory=dict)
    feeder: FeederToCheck | None = None
    nozzle: NozzleName | None = None


@dataclass(kw_only=True)
class FeederToCheck:
    name: str
    is_present: bool = False
    pick_xyz: Vec3 | None = None
    part_name: str
    nozzle: NozzleName = "left"
    was_checked: bool = False

    def must_check(self) -> bool:
        return self.pick_xyz is None or not self.is_present


@dataclass(kw_only=True)
class CheckBoardsState:
    boards: dict[str, BoardToCheck] = field(default_factory=dict)
    board: BoardToCheck | None = None
    fiducial: FiducialToCheck | None = None


@dataclass(kw_only=True)
class BoardToCheck:
    name: str
    fiducials: dict[str, FiducialToCheck] = field(default_factory=dict)
    rough_pose: BoardPose
    measured_pose: BoardPose | None = None
    was_checked: bool = False


@dataclass(kw_only=True)
class FiducialToCheck:
    board_name: str
    name: str
    light_sensitivity: float
    diameter: float
    was_checked: bool = False


class PromptMessage(enum.StrEnum):
    ask_mechanical_home = enum.auto()
    ask_redo_mechanical_home = enum.auto()
    ask_visual_home = enum.auto()
    retry_visual_home = enum.auto()
    confirm_visually_homed = enum.auto()
    ask_check_primary_nozzle_offset = enum.auto()
    retry_calibrate_nozzle_offset = enum.auto()
    confirm_nozzle_calibration = enum.auto()
    confirm_nozzle_on_datum = enum.auto()
    ask_check_other_nozzle_offsets = enum.auto()
    ask_check_bottom_camera = enum.auto()
    ask_check_feeders = enum.auto()
    ask_feeder_not_present = enum.auto()
    ask_check_feeder_location = enum.auto()
    confirm_feeder_location = enum.auto()
    ask_check_boards = enum.auto()
    ask_check_board_pose = enum.auto()
    retry_fiducial_location = enum.auto()
    confirm_fiducial_location = enum.auto()
    ask_start_flight = enum.auto()
