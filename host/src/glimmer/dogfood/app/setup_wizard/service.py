# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass, field
from enum import StrEnum
from typing import Final, Protocol

from glimmer.common.events import Emitter, Listen
from glimmer.dogfood.app import managed_images
from glimmer.dogfood.app import settings as settingspkg
from glimmer.dogfood.app.checks import (
    bottom_camera,
    mechanical_home,
    primary_nozzle,
    secondary_nozzle,
    visual_home,
)
from glimmer.dogfood.common import wizard as wizardpkg

from . import basic_settings, camera_connection, machine_connection
from .machine import Machine

type StepService = (
    machine_connection.Service
    | camera_connection.Service
    | mechanical_home.Service
    | visual_home.Service
    | primary_nozzle.Service
    | basic_settings.Service
    | bottom_camera.Service
    | secondary_nozzle.Service
)


class StepName(StrEnum):
    MACHINE_CONNECTION = enum.auto()
    CAMERA_CONNECTION = enum.auto()
    BASIC_SETTINGS = enum.auto()
    MECHANICAL_HOME = enum.auto()
    VISUAL_HOME = enum.auto()
    PRIMARY_NOZZLE = enum.auto()
    BOTTOM_CAMERA = enum.auto()
    SECONDARY_NOZZLE = enum.auto()
    # TODO: Review


type SetupWizard = wizardpkg.Wizard[StepName]


class IReadOnlyService(Protocol):
    on_changed: Final[Listen[SetupWizard]]

    def get(self) -> SetupWizard: ...

    machine_connection: Final[machine_connection.IReadOnlyService]
    camera_connection: Final[camera_connection.IReadOnlyService]
    basic_settings: Final[basic_settings.IReadOnlyService]
    mechanical_home: Final[mechanical_home.IReadOnlyService]
    visual_home: Final[visual_home.IReadOnlyService]
    primary_nozzle: Final[primary_nozzle.IReadOnlyService]
    bottom_camera: Final[bottom_camera.IReadOnlyService]
    secondary_nozzle: Final[secondary_nozzle.IReadOnlyService]
    # review: Final[review.IReadOnlyService]


@dataclass(kw_only=True)
class Service:
    settings: Final[settingspkg.Service]
    machine: Final[Machine]
    images: Final[managed_images.IWriter]

    on_changed: Final[Emitter[SetupWizard]] = field(default_factory=Emitter)
    on_done: Final[Emitter[SetupWizard]] = field(default_factory=Emitter)

    machine_connection: machine_connection.Service = field(init=False)
    camera_connection: camera_connection.Service = field(init=False)
    basic_settings: basic_settings.Service = field(init=False)
    mechanical_home: mechanical_home.Service = field(init=False)
    visual_home: visual_home.Service = field(init=False)
    primary_nozzle: primary_nozzle.Service = field(init=False)
    bottom_camera: bottom_camera.Service = field(init=False)
    secondary_nozzle: secondary_nozzle.Service = field(init=False)
    # review: review.Service = field(init=False)

    _wizard: wizardpkg.Service[StepName] = field(init=False, repr=False)

    def __post_init__(self):
        self.machine_connection = machine_connection.Service(
            machine=self.machine.machine_connection,
            settings=self.settings,
        )
        self.camera_connection = camera_connection.Service(
            machine=self.machine.camera_connection,
            settings=self.settings,
        )
        self.basic_settings = basic_settings.Service(
            settings=self.settings,
        )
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

        step_services = {
            StepName.MACHINE_CONNECTION: self.machine_connection,
            StepName.CAMERA_CONNECTION: self.camera_connection,
            StepName.BASIC_SETTINGS: self.basic_settings,
            StepName.MECHANICAL_HOME: self.mechanical_home,
            StepName.VISUAL_HOME: self.visual_home,
            StepName.PRIMARY_NOZZLE: self.primary_nozzle,
            StepName.BOTTOM_CAMERA: self.bottom_camera,
            StepName.SECONDARY_NOZZLE: self.secondary_nozzle,
        }

        self._wizard = wizardpkg.Service(step_services=step_services)
        self._wizard.on_changed.add_listener(self.on_changed.emit)
        self._wizard.on_done.add_listener(self.on_done.emit)

        for name, svc in step_services.items():
            svc.on_done(
                lambda check, name=name: self._wizard.handle_step_done(
                    step_name=name,
                    outcome=check.outcome,
                )
            )

    def get(self) -> SetupWizard:
        return self._wizard.get()

    def start(self):
        """Starts or re-starts preflight."""
        self._wizard.reset()
        self._wizard.start()

    def cancel(self):
        self._wizard.cancel()
