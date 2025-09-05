# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from typing import cast

import numpy as np

from glimmer.common.geometry import Angle, Vec2
from glimmer.common.numpy_ext import Float64x2Array
from glimmer.common.testing import OnFailFixture
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.pnp.placement_pose import PlacementPose
from glimmer.simulator import PartInfo, Simulator

from .flight_simulation import FlightSimulation


def test_check_board_placements_consistency(onfail: OnFailFixture):
    # This tests check_board_placements against parts that have been *directly* added to the simulator. The goal is to
    # make sure that there aren't unexpected sources of error introduced by the simulator or the process of finding
    # parts.

    simulator = Simulator()
    lumen = simulator.lumen
    board = lumen.datum_board

    # Generate parts
    parts_and_poses = [
        (
            PartInfo.load("R_0603_1608Metric"),
            PlacementPose(reference=f"R{int(x)}", local_position=Vec2(x, 0), local_rotation=Angle(degrees=r)),
        )
        for x, r in cast(Float64x2Array, np.linspace([0, -360], [20, 360], num=10))
    ]
    placement_poses = BoardPosedPlacements.create(
        board_pose=board.pose(), placement_poses=[placement for _, placement in parts_and_poses]
    )

    # Add the parts directly to the simulator
    for part, placement in parts_and_poses:
        pose = placement_poses[placement.reference]
        lumen.add_part(part, position=pose.world_position, rotation=pose.world_rotation)

    # Use JobSimulation to check the part placements.
    job_sim = FlightSimulation(simulator=simulator)
    result = job_sim.check_board_placements(board=board, parts_and_poses=parts_and_poses)

    onfail(result.save_images)

    assert result.mean_error() == 0
