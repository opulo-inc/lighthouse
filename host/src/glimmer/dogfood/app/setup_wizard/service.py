# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass
from enum import StrEnum
from typing import Final

from glimmer.dogfood.app.flows import (
    bottom_camera,
    mechanical_home,
    primary_nozzle,
    secondary_nozzle,
    visual_home,
)
from glimmer.dogfood.common import wizard as wizardpkg

from . import basic_settings, camera_connection, machine_connection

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
type SetupWizardService = wizardpkg.Service[StepName]


@dataclass(kw_only=True, repr=False, slots=True, frozen=True)
class Flows:
    mechanical_home: Final[mechanical_home.Service]
    visual_home: Final[visual_home.Service]
    primary_nozzle: Final[primary_nozzle.Service]
    bottom_camera: Final[bottom_camera.Service]
    secondary_nozzle: Final[secondary_nozzle.Service]

    machine_connection: Final[machine_connection.Service]
    camera_connection: Final[camera_connection.Service]
    basic_settings: Final[basic_settings.Service]


def create(flows: Flows) -> SetupWizardService:
    step_services: dict[StepName, StepService] = {
        StepName.MACHINE_CONNECTION: flows.machine_connection,
        StepName.CAMERA_CONNECTION: flows.camera_connection,
        StepName.BASIC_SETTINGS: flows.basic_settings,
        StepName.MECHANICAL_HOME: flows.mechanical_home,
        StepName.VISUAL_HOME: flows.visual_home,
        StepName.PRIMARY_NOZZLE: flows.primary_nozzle,
        StepName.BOTTOM_CAMERA: flows.bottom_camera,
        StepName.SECONDARY_NOZZLE: flows.secondary_nozzle,
    }
    wizard = wizardpkg.Service(
        name="setup",
        step_services=step_services,
    )
    return wizard
