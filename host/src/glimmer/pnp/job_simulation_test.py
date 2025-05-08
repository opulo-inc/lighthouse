# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import numpy as np

from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.testing import OnFailFixture
from glimmer.pnp.board_posed_placements import BoardPosedPlacements
from glimmer.pnp.job_simulation import JobSimulation
from glimmer.pnp.placement_info import PlacementInfo
from glimmer.simulator import PartInfo, Simulator


def test_check_board_placements_consistency(onfail: OnFailFixture):
    # This tests check_board_placements against parts that have been *directly* added to the simulator. The goal is to
    # make sure that there aren't unexpected sources of error introduced by the simulator or the process of finding
    # parts.

    simulator = Simulator()
    lumen = simulator.lumen
    board = lumen.datum_board

    # Generate parts
    parts_and_placements = [
        (PartInfo.load("R_0603_1608Metric"), PlacementInfo(reference=f"R{int(x)}", position=Vec2(x, 0), rotation=r))
        for x, r in np.linspace([0, -360], [20, 360], num=10)
    ]
    placement_poses = BoardPosedPlacements(
        board_pose=board.pose(), placements=[placement for _, placement in parts_and_placements]
    )

    # Add the parts directly to the simulator
    for part, placement in parts_and_placements:
        pose = placement_poses[placement.reference]
        lumen.add_part(part, position=pose.world_position(), rotation=pose.world_rotation())

    # Use JobSimulation to check the part placements.
    job_sim = JobSimulation(simulator=simulator)
    result = job_sim.check_board_placements(board=board, parts_and_placements=parts_and_placements)

    onfail(result.save_images)

    assert result.mean_error() == 0
