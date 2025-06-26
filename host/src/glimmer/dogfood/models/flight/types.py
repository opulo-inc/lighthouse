# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Callable
from dataclasses import dataclass, field
from types import EllipsisType
from typing import Protocol

from glimmer.common.canvas2d import IImageBitmap, SupportsToImage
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
    context: ProgressContext | None = field(default=None)


# TODO: Make this a proper type
type ProgressContext = dict[str, str]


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


def assert_progress(
    state: State,
    match_message: str,
    match_context: dict[str, str | EllipsisType] | None = None,
) -> None:
    __tracebackhide__ = True
    prompt = state.prompt
    assert prompt is not None, "expected prompt, got None"
    message, context = prompt.message, state.context

    assert message == match_message, f"prompt message {message} did not match {match_message}"

    if match_context is not None:
        options_context_common = f"expected context to be {match_context!r}, got {context!r}"
        context = context or {}

        for key, value in match_context.items():
            assert key in context, f"{options_context_common}, missing key {key!r}"
            if value is not ...:
                assert context[key] == value, (
                    f"{options_context_common}, key {key!r} had value {context[key]!r}, expected {value!r}"
                )
