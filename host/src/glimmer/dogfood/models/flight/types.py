# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Protocol

from glimmer.common.canvas2d import IImageBitmap, SupportsToImage
from glimmer.common.geometry import Vec3
from glimmer.dogfood.core.workflow import HandlerAction, IAction
from glimmer.dogfood.models import PartConfig, jogger, prompt
from glimmer.dogfood.models.job import Job
from glimmer.dogfood.models.photon_feeders import PhotonFeeders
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


@dataclass(kw_only=True, frozen=True)
class Provider(IProvider):
    job: Job
    feeders: PhotonFeeders
    pnp: PickAndPlace
    set_vision_snapshot: Callable[[IImageBitmap | SupportsToImage], None]


type Action = HandlerAction | IAction


@dataclass(kw_only=True)
class State:
    complete: bool = False

    action: Action | None = None
    prompt: PromptState = field(default_factory=PromptState)

    jogger: jogger.State | None = None

    part: PartConfig | None = None
    context: ProgressContext = field(default_factory=lambda: ProgressContext())
    measurement: MeasurementState | None = None


@dataclass(kw_only=True)
class ProgressContext:
    board_name: str | None = None
    placement_reference: str | None = None
    part_name: str | None = None
    nozzle: str | None = None
    feeder_name: str | None = None
    pick_xyz: Vec3 | None = None
    place_xyz: Vec3 | None = None


@dataclass(kw_only=True)
class MeasurementState:
    error: str | None = None
    has_image: bool = False


class ProgressMessage(enum.StrEnum):
    not_started = enum.auto()
    on_board = enum.auto()
    on_placement = enum.auto()
    feeding_part = enum.auto()
    picking_part = enum.auto()
    visually_aligning_part = enum.auto()
    retry_visual_align = enum.auto()
    confirm_visual_align = enum.auto()
    nonvisually_aligning_part = enum.auto()
    placing_part = enum.auto()
    parking = enum.auto()
    done = enum.auto()
