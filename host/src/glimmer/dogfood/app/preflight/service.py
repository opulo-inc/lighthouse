# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.dogfood.app import feeders, job, managed_images, settings
from glimmer.dogfood.app.checks import bottom_camera, mechanical_home, primary_nozzle, secondary_nozzle, visual_home
from glimmer.dogfood.common.wizard import model as w
from glimmer.dogfood.common.wizard import service as ws

from . import (
    boards,
    review,
)
from . import (
    feeders as check_feeders,
)
from .machine import Machine

type StepService = (
    boards.Service
    | bottom_camera.Service
    | feeders.Service
    | mechanical_home.Service
    | primary_nozzle.Service
    | review.Service
    | secondary_nozzle.Service
    | visual_home.Service
)


class StepName(StrEnum):
    MECHANICAL_HOME = enum.auto()
    VISUAL_HOME = enum.auto()
    PRIMARY_NOZZLE = enum.auto()
    BOTTOM_CAMERA = enum.auto()
    SECONDARY_NOZZLE = enum.auto()
    FEEDERS = enum.auto()
    BOARDS = enum.auto()
    REVIEW = enum.auto()


type PreflightWizard = w.Wizard[StepName]


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[PreflightWizard]]

    def get(self) -> PreflightWizard: ...

    mechanical_home: Final[mechanical_home.IReadOnlyService]
    visual_home: Final[visual_home.IReadOnlyService]
    primary_nozzle: Final[primary_nozzle.IReadOnlyService]
    bottom_camera: Final[bottom_camera.IReadOnlyService]
    secondary_nozzle: Final[secondary_nozzle.IReadOnlyService]
    check_feeders: Final[check_feeders.IReadOnlyService]
    boards: Final[boards.IReadOnlyService]
    review: Final[review.IReadOnlyService]


@dataclass(kw_only=True)
class Service:
    settings: Final[settings.Service]
    machine: Final[Machine]
    feeders: Final[feeders.Service]
    job: Final[job.Service]
    images: Final[managed_images.IWriter]

    on_changed: Final[Emitter[PreflightWizard]] = field(default_factory=Emitter, repr=False, init=False)
    on_done: Final[Emitter[PreflightWizard]] = field(default_factory=Emitter, repr=False, init=False)

    mechanical_home: mechanical_home.Service = field(init=False, repr=False)
    visual_home: visual_home.Service = field(init=False, repr=False)
    primary_nozzle: primary_nozzle.Service = field(init=False, repr=False)
    bottom_camera: bottom_camera.Service = field(init=False, repr=False)
    secondary_nozzle: secondary_nozzle.Service = field(init=False, repr=False)
    check_feeders: check_feeders.Service = field(init=False, repr=False)
    boards: boards.Service = field(init=False, repr=False)
    review: review.Service = field(init=False, repr=False)

    _wizard: ws.Service[StepName] = field(init=False, repr=False)

    def __post_init__(self):
        self.mechanical_home = mechanical_home.Service(
            machine=self.machine.mechanical_home,
        )
        self.visual_home = visual_home.Service(
            machine=self.machine.visual_home,
            settings=self.settings,
            images=self.images,
        )
        self.primary_nozzle = primary_nozzle.Service(
            machine=self.machine.primary_nozzle,
            settings=self.settings,
        )
        self.bottom_camera = bottom_camera.Service(
            machine=self.machine.bottom_camera,
            settings=self.settings,
            images=self.images,
        )
        self.secondary_nozzle = secondary_nozzle.Service(
            machine=self.machine.secondary_nozzle,
            settings=self.settings,
            images=self.images,
        )
        self.check_feeders = check_feeders.Service(
            machine=self.machine.feeders,
            feeders=self.feeders,
        )
        self.boards = boards.Service(
            machine=self.machine.boards,
            images=self.images,
            job=self.job,
        )
        self.review = review.Service(
            machine=self.machine.review,
            feeders=self.feeders,
            settings=self.settings,
            job=self.job,
        )

        step_services = {
            StepName.MECHANICAL_HOME: self.mechanical_home,
            StepName.VISUAL_HOME: self.visual_home,
            StepName.PRIMARY_NOZZLE: self.primary_nozzle,
            StepName.BOTTOM_CAMERA: self.bottom_camera,
            StepName.SECONDARY_NOZZLE: self.secondary_nozzle,
            StepName.FEEDERS: self.check_feeders,
            StepName.BOARDS: self.boards,
            StepName.REVIEW: self.review,
        }

        self._wizard = ws.Service(step_services=step_services)
        self._wizard.on_changed.add_listener(self.on_changed.emit)
        self._wizard.on_done.add_listener(self.on_done.emit)

        for name, svc in step_services.items():
            svc.on_done(
                lambda check, name=name: self._wizard.handle_step_done(
                    step_name=name,
                    outcome=w.StepOutcome(check.outcome),
                )
            )

    def get(self) -> PreflightWizard:
        return self._wizard.get()

    def start(self):
        """Starts or re-starts preflight."""
        self._wizard.reset()
        self._wizard.start()

    def cancel(self):
        self._wizard.cancel()
