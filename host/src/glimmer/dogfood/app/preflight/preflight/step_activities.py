# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass
from typing import override

from glimmer.dogfood.app.preflight import (
    check_boards,
    check_bottom_camera,
    check_feeders,
    check_mechanical_home,
    check_primary_nozzle,
    check_secondary_nozzle,
    check_visual_home,
    review,
)
from glimmer.dogfood.framework import BaseActivity, action

from .step_services import StepServiceStub


def create_step_activity(service: object):
    match service:
        case check_mechanical_home.CheckMechanicalHomeService():
            return check_mechanical_home.CheckMechanicalHomeActivity(service=service)
        case check_visual_home.CheckVisualHomeService():
            return check_visual_home.CheckVisualHomeActivity(service=service)
        case check_primary_nozzle.CheckPrimaryNozzleService():
            return check_primary_nozzle.CheckPrimaryNozzleActivity(service=service)
        case check_bottom_camera.CheckBottomCameraService():
            return check_bottom_camera.CheckBottomCameraActivity(service=service)
        case check_secondary_nozzle.CheckSecondaryNozzleService():
            return check_secondary_nozzle.CheckSecondaryNozzleActivity(service=service)
        case check_feeders.CheckFeedersService():
            return check_feeders.CheckFeedersActivity(service=service)
        case check_boards.CheckBoardsService():
            return check_boards.CheckBoardsActivity(service=service)
        case review.ReviewService():
            return review.ReviewActivity(service=service)
        case StepServiceStub():
            return StepActivityStub(service=service)
        case _:
            msg = f"can't construct activity for unknown service {type(service)!r}"
            raise RuntimeError(msg)


@dataclass(kw_only=True)
class StepActivityStub(BaseActivity):
    service: StepServiceStub

    @property
    @override
    def state(self) -> str:
        return self.service.step.name

    @action
    def complete(self):
        self.service.complete()
        self.context.pop_activity()

    @action
    def skip(self):
        self.service.skip()
        self.context.pop_activity()
