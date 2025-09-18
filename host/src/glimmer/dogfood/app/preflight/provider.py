# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from .steps import (
    check_board,
    check_boards,
    check_bottom_camera,
    check_feeder,
    check_feeders,
    check_mechanical_home,
    check_primary_nozzle,
    check_secondary_nozzle,
    check_visual_home,
    review_preflight,
)


class IProvider(
    check_mechanical_home.IProvider,
    check_visual_home.IProvider,
    check_bottom_camera.IProvider,
    check_feeders.IProvider,
    check_feeder.IProvider,
    check_boards.IProvider,
    check_board.IProvider,
    check_primary_nozzle.IProvider,
    check_secondary_nozzle.IProvider,
    review_preflight.IProvider,
    Protocol,
):
    pass

    def must_mechanical_home(self) -> bool: ...
    def must_visual_home(self) -> bool: ...
    def must_calibrate_primary_nozzle(self) -> bool: ...
    def must_calibrate_bottom_camera(self) -> bool: ...
    def must_calibrate_secondary_nozzle(self) -> bool: ...
