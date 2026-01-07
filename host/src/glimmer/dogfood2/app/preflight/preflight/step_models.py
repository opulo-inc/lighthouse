# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from glimmer.dogfood2.app.preflight.check_board import CheckBoard
from glimmer.dogfood2.app.preflight.check_boards import CheckBoards
from glimmer.dogfood2.app.preflight.check_bottom_camera import CheckBottomCamera
from glimmer.dogfood2.app.preflight.check_feeder import CheckFeeder
from glimmer.dogfood2.app.preflight.check_feeders import CheckFeeders
from glimmer.dogfood2.app.preflight.check_mechanical_home import CheckMechanicalHome
from glimmer.dogfood2.app.preflight.check_primary_nozzle import CheckPrimaryNozzle
from glimmer.dogfood2.app.preflight.check_secondary_nozzle import CheckSecondaryNozzle
from glimmer.dogfood2.app.preflight.check_visual_home import CheckVisualHome
from glimmer.dogfood2.app.preflight.review import Review

type StepModel = (
    CheckBoards
    | CheckBottomCamera
    | CheckFeeders
    | CheckMechanicalHome
    | CheckPrimaryNozzle
    | CheckSecondaryNozzle
    | CheckVisualHome
    | Review
)

__all__ = [
    "CheckBoard",
    "CheckBoards",
    "CheckBottomCamera",
    "CheckFeeder",
    "CheckFeeders",
    "CheckMechanicalHome",
    "CheckPrimaryNozzle",
    "CheckSecondaryNozzle",
    "CheckVisualHome",
    "Review",
]
