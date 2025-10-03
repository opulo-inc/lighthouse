# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import cast

import numpy as np

from glimmer.common.geometry import Angle, Vec2
from glimmer.common.numpy_ext import Float64x2Array
from glimmer.common.testing import OnFailFixture
from glimmer.pnp.placement_pose import PlacementPose
from glimmer.simulator import Simulator

from .simulator_placement_checker import SimulatorPlacementChecker


def test_check_board_placements_consistency(onfail: OnFailFixture):
    # This tests check_board_placements against parts that have been *directly* added to the simulator. The goal is to
    # make sure that there aren't unexpected sources of error introduced by the simulator or the process of finding
    # parts.

    simulator = Simulator()
    lumen = simulator.lumen
    board = lumen.datum_board

    # Generate a list of placements
    placements = [
        PlacementPose(
            name=f"R{int(x)}",
            local_position=Vec2(x, 0),
            local_rotation=Angle(degrees=r),
            board_pose=board.pose(),
        )
        for x, r in cast(Float64x2Array, np.linspace([0, -360], [20, 360], num=10))
    ]

    # Spawn all the placements into the simulator
    for placement in placements:
        lumen.add_part(
            name=placement.name,
            definition="R_0603_1608Metric",
            position=placement.world_position,
            rotation=placement.world_rotation,
        )

    # Check the placements.
    checker = SimulatorPlacementChecker(simulator=simulator)
    checker.add_board("board", board)
    checker.add_part("part", "R_0603_1608Metric")

    placements_to_check = [(placement, "part") for placement in placements]

    result = checker.check_board(
        board_name="board",
        placements=placements_to_check,
    )

    onfail(result.save_images)

    assert result.mean_error() == 0, "error should be zero since these are all perfectly placed"
