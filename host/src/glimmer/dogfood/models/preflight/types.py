# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Literal, Protocol

from glimmer.common.canvas2d import IImageBitmap, SupportsToImage
from glimmer.common.geometry import Vec2
from glimmer.dogfood.core.workflow import HandlerAction, IAction
from glimmer.dogfood.models.job import Job
from glimmer.dogfood.models.photon_feeders import PhotonFeeders
from glimmer.pnp.pnp import PickAndPlace

from ._prompt import InvalidAnswerError as PromptInvalidAnswerError
from ._prompt import State as PromptState

type NozzleName = Literal["left", "right"]
type JoggerName = Literal["left", "right", "head"]
type JoggerAxes = Literal["xy", "xyz"]
type CameraName = Literal["top", "bottom"]
type PromptOption = Literal["cancel", "yes", "confirm", "skip", "retry", "continue"]
type PromptOptions = tuple[PromptOption, ...]
type PromptAnswer = PromptOption
type StepStatus = Literal["not_run", "pending", "complete", "skipped"]
type Action = HandlerAction | IAction

InvalidAnswerError = PromptInvalidAnswerError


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


@dataclass(kw_only=True)
class State:
    prompt: PromptState = field(default_factory=PromptState)
    action: Action | None = None

    # Steps/progression
    steps: Steps = field(default_factory=lambda: Steps())
    checked_nozzles: set[NozzleName] = field(default_factory=set)
    checked_feeders: set[str] = field(default_factory=set)
    checked_boards: set[str] = field(default_factory=set)

    # Step context
    prompt_context: PromptContext = field(default_factory=lambda: PromptContext())
    jogger: Jogger | None = None
    measurement: Measurement | None = None


@dataclass(kw_only=True)
class Steps:
    check_mechanical_home: StepStatus = field(default="not_run")
    check_visual_home: StepStatus = field(default="not_run")
    check_nozzles: StepStatus = field(default="not_run")
    check_feeders: StepStatus = field(default="not_run")
    check_boards: StepStatus = field(default="not_run")
    check_flight: StepStatus = field(default="not_run")


@dataclass(kw_only=True)
class PromptContext:
    nozzle: str | None = None
    board_name: str | None = None
    feeder_name: str | None = None
    fiducial_name: str | None = None


@dataclass(kw_only=True)
class Measurement:
    camera: CameraName
    position: Vec2
    error: str | None = None
    has_image: bool = False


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


class PromptMessage(enum.StrEnum):
    ask_mechanical_home = enum.auto()
    ask_visual_home = enum.auto()
    retry_visual_home = enum.auto()
    confirm_visually_homed = enum.auto()
    ask_check_nozzle_offsets = enum.auto()
    retry_calibrate_nozzle_offset = enum.auto()
    confirm_nozzle_offset = enum.auto()
    ask_check_feeders = enum.auto()
    ask_feeder_not_present = enum.auto()
    ask_check_feeder_location = enum.auto()
    confirm_feeder_location = enum.auto()
    ask_check_boards = enum.auto()
    ask_check_board_pose = enum.auto()
    retry_fiducial_location = enum.auto()
    confirm_fiducial_location = enum.auto()
    ask_start_flight = enum.auto()
