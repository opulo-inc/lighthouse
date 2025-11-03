# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Top-level domain model for Preflight."""

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from typing import Any

from glimmer.common.change_notifier import ChangeNotifier

from .preflight import Preflight
from .provider import IProvider
from .steps import (
    CheckBoards,
    CheckBottomCamera,
    CheckFeeders,
    CheckMechanicalHome,
    CheckPrimaryNozzle,
    CheckSecondaryNozzle,
    CheckVisualHome,
    ReviewPreflight,
)
from .types import ConfirmedBoards, ConfirmedFeeders, ConfirmedNozzleXY, ConfirmedNozzleXYZ, ConfirmedVisualHome


@dataclass(kw_only=True)
class PreflightSequence(ChangeNotifier):
    provider: IProvider = field(repr=False)
    preflight: Preflight = field(repr=False)

    steps: dict[str, Step] = field(init=False, repr=False)

    def __post_init__(self):
        self.steps = {name: NotStartedStep(name=name) for name in StepName}

    @property
    def completed(self) -> bool:
        return all(isinstance(step, CompletedStep | SkippedStep) for step in self.steps.values())

    @property
    def current_step(self) -> Step | None:
        for step in self.steps.values():
            match step:
                case NotStartedStep() | InProgressStep():
                    return step
                case _:
                    continue
        return None

    def step_once(self) -> InProgressStep | None:
        for step in self.steps.values():
            match step:
                case NotStartedStep():
                    handler = create_step_handler(
                        step_name=step.name,
                        provider=self.provider,
                        preflight=self.preflight,
                    )
                    step_ = self.steps[step.name] = InProgressStep(name=step.name, handler=handler)
                    return step_

                case InProgressStep() if step.handler.completed:
                    self.steps[step.name] = step.as_completed()
                    continue

                case InProgressStep() if getattr(step.handler, "skipped", False):
                    self.steps[step.name] = step.as_skipped()
                    continue

                case InProgressStep():
                    return step

                case CompletedStep() | SkippedStep():
                    continue

        return None

    def restart_review(self):
        # TODO: HACK: This is not a great way to do this lol
        review_step = self.steps[StepName.REVIEW]
        assert isinstance(review_step, CompletedStep)
        review_step = review_step.as_not_started()
        self.steps[review_step.name] = review_step


type StepHandler = (
    CheckMechanicalHome
    | CheckVisualHome
    | CheckPrimaryNozzle
    | CheckBottomCamera
    | CheckSecondaryNozzle
    | CheckFeeders
    | CheckBoards
    | ReviewPreflight
)


def create_step_handler(step_name: StepName, provider: IProvider, preflight: Preflight) -> StepHandler:
    repository = _Repository(preflight=preflight)
    match step_name:
        case StepName.MECHANICAL_HOME:
            return CheckMechanicalHome(
                provider=provider,
                required=provider.must_mechanical_home(),
            )
        case StepName.VISUAL_HOME:
            return CheckVisualHome(
                provider=provider,
                repository=repository,
                initial=preflight.visual_home,
                required=provider.must_visual_home(),
            )
        case StepName.PRIMARY_NOZZLE:
            return CheckPrimaryNozzle(
                provider=provider,
                repository=repository,
                initial=preflight.primary_nozzle,
                required=provider.must_calibrate_primary_nozzle(),
            )
        case StepName.BOTTOM_CAMERA:
            return CheckBottomCamera(
                provider=provider,
                # TODO: repository
                # TODO: initial
                required=provider.must_calibrate_bottom_camera(),
            )
        case StepName.SECONDARY_NOZZLE:
            return CheckSecondaryNozzle(
                provider=provider,
                repository=repository,
                initial=preflight.secondary_nozzle,
                required=provider.must_calibrate_secondary_nozzle(),
            )
        case StepName.FEEDERS:
            return CheckFeeders(
                provider=provider,
                repository=repository,
                initial=preflight.feeders,
            )
        case StepName.BOARDS:
            return CheckBoards(
                provider=provider,
                repository=repository,
                initial=preflight.boards,
            )
        case StepName.REVIEW:
            return ReviewPreflight(
                provider=provider,
                preflight=preflight,
            )


class StepName(enum.StrEnum):
    MECHANICAL_HOME = enum.auto()
    VISUAL_HOME = enum.auto()
    PRIMARY_NOZZLE = enum.auto()
    BOTTOM_CAMERA = enum.auto()
    SECONDARY_NOZZLE = enum.auto()
    FEEDERS = enum.auto()
    BOARDS = enum.auto()
    REVIEW = enum.auto()


class StepState(enum.StrEnum):
    NOT_STARTED = enum.auto()
    IN_PROGRESS = enum.auto()
    COMPLETED = enum.auto()
    SKIPPED = enum.auto()


@dataclass(kw_only=True, slots=True, frozen=True)
class NotStartedStep:
    state = StepState.NOT_STARTED
    name: StepName


@dataclass(kw_only=True, slots=True, frozen=True)
class InProgressStep:
    state = StepState.IN_PROGRESS
    name: StepName
    handler: StepHandler

    def as_completed(self):
        return CompletedStep(name=self.name, handler=self.handler)

    def as_skipped(self):
        return SkippedStep(name=self.name, handler=self.handler)


@dataclass(kw_only=True, slots=True, frozen=True)
class CompletedStep:
    state = StepState.COMPLETED
    name: StepName
    handler: StepHandler

    # TODO: HACK: This is a bad way to do this lol
    def as_not_started(self):
        return NotStartedStep(name=self.name)


@dataclass(kw_only=True, slots=True, frozen=True)
class SkippedStep:
    state = StepState.COMPLETED
    name: StepName
    handler: StepHandler


type Step = NotStartedStep | InProgressStep | CompletedStep | SkippedStep


@dataclass(kw_only=True, frozen=True, slots=True)
class _Repository:
    preflight: Preflight

    def save_confirmed_visual_home(self, visual_home: ConfirmedVisualHome):
        self.preflight.confirmed_visual_home = visual_home

    def save_confirmed_primary_nozzle(self, nozzle: ConfirmedNozzleXYZ):
        self.preflight.confirmed_primary_nozzle = nozzle

    def save_confirmed_secondary_nozzle(self, nozzle: ConfirmedNozzleXY):
        self.preflight.confirmed_secondary_nozzle = nozzle

    def save_confirmed_bottom_camera(self, camera: Any):
        # TODO: make confirmed an actual type and write it back to the job
        pass

    def save_confirmed_feeders(self, feeders: ConfirmedFeeders):
        self.preflight.confirmed_feeders = feeders

    def save_confirmed_boards(self, boards: ConfirmedBoards):
        self.preflight.confirmed_boards = boards
