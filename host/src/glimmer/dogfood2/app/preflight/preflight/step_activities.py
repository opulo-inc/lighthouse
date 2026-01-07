# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.dogfood2.app.preflight.check_boards import CheckBoardsActivity
from glimmer.dogfood2.app.preflight.check_bottom_camera import CheckBottomCameraActivity
from glimmer.dogfood2.app.preflight.check_feeders import CheckFeedersActivity
from glimmer.dogfood2.app.preflight.check_mechanical_home import CheckMechanicalHomeActivity
from glimmer.dogfood2.app.preflight.check_primary_nozzle import CheckPrimaryNozzleActivity
from glimmer.dogfood2.app.preflight.check_secondary_nozzle import CheckSecondaryNozzleActivity
from glimmer.dogfood2.app.preflight.check_visual_home import CheckVisualHomeActivity
from glimmer.dogfood2.app.preflight.review import ReviewActivity

from .step_services import (
    CheckBoardsService,
    CheckBottomCameraService,
    CheckFeedersService,
    CheckMechanicalHomeService,
    CheckPrimaryNozzleService,
    CheckSecondaryNozzleService,
    CheckVisualHomeService,
    ReviewService,
    StepService,
)

type StepActivity = (
    CheckMechanicalHomeActivity
    | CheckVisualHomeActivity
    | CheckPrimaryNozzleActivity
    | CheckBottomCameraActivity
    | CheckSecondaryNozzleActivity
    | CheckFeedersActivity
    | CheckBoardsActivity
    | ReviewActivity
)


def create_step_activity(service: StepService) -> StepActivity:
    match service:
        case CheckMechanicalHomeService():
            return CheckMechanicalHomeActivity(service=service)
        case CheckVisualHomeService():
            return CheckVisualHomeActivity(service=service)
        case CheckPrimaryNozzleService():
            return CheckPrimaryNozzleActivity(service=service)
        case CheckBottomCameraService():
            return CheckBottomCameraActivity(service=service)
        case CheckSecondaryNozzleService():
            return CheckSecondaryNozzleActivity(service=service)
        case CheckFeedersService():
            return CheckFeedersActivity(service=service)
        case CheckBoardsService():
            return CheckBoardsActivity(service=service)
        case ReviewService():
            return ReviewActivity(service=service)
        case _:
            msg = f"can't construct activity for unknown service {type(service)!r}"
            raise TypeError(msg)
