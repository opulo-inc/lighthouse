# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import Protocol

from . import (
    check_boards,
    check_bottom_camera,
    check_feeders,
    check_mechanical_home,
    check_primary_nozzle,
    check_secondary_nozzle,
    check_visual_home,
)


class IProvider(
    check_mechanical_home.IProvider,
    check_visual_home.IProvider,
    check_bottom_camera.IProvider,
    check_feeders.IProvider,
    check_boards.IProvider,
    check_primary_nozzle.IProvider,
    check_secondary_nozzle.IProvider,
    Protocol,
):
    pass
