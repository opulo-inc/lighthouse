# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from dataclasses import dataclass
from enum import StrEnum

from glimmer.dogfood.app.flows import mechanical_home, visual_home
from glimmer.dogfood.common import wizard as wizardpkg

from . import (
    boards,
    review,
)
from . import (
    feeders as check_feeders,
)

type StepService = (
    boards.Service | check_feeders.Service | mechanical_home.Service | review.Service | visual_home.Service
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


type PreflightWizard = wizardpkg.Wizard[StepName]
type PreflightWizardService = wizardpkg.Service[StepName]


@dataclass(kw_only=True, slots=True, frozen=True, repr=False)
class Flows:
    mechanical_home: mechanical_home.Service
    visual_home: visual_home.Service
    feeders: check_feeders.Service
    boards: boards.Service
    review: review.Service


def create(flows: Flows) -> PreflightWizardService:
    step_services: dict[StepName, StepService] = {
        StepName.MECHANICAL_HOME: flows.mechanical_home,
        StepName.VISUAL_HOME: flows.visual_home,
        StepName.FEEDERS: flows.feeders,
        StepName.BOARDS: flows.boards,
        StepName.REVIEW: flows.review,
    }

    wizard = wizardpkg.Service(
        name="preflight",
        step_services=step_services,
    )

    return wizard
