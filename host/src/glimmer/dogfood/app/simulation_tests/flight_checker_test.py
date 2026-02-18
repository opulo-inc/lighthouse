# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable
from typing import cast

import numpy as np

import glimmer.simulator
from glimmer.common.geometry import Angle, Vec2
from glimmer.common.numpy_ext import Float64x2Array
from glimmer.common.testing import OnFailFixture
from glimmer.common.testing.image_diff import assert_images
from glimmer.pnp.placement_pose import PlacementPose

from .flight_checker import Checker, Placement

TEST_PART_DEFINITION = "R_0603_1608Metric"


def setup_placements(
    simulator: glimmer.simulator.Simulator,
    *,
    positional_offset: Vec2 | None = None,
    rotational_offset: Angle | None = None,
) -> Iterable[Placement]:
    lumen = simulator.lumen
    board = lumen.datum_board

    placements = [
        Placement(
            pose=PlacementPose(
                name=f"R{int(x)}",
                local_position=Vec2(x, 0),
                local_rotation=Angle(degrees=r),
                board_pose=board.pose(),
            ),
            part="part",
        )
        for x, r in cast(
            Float64x2Array,
            np.linspace(
                [0, -360],
                [20, 360],
                num=10,
            ),
        )
    ]

    # Spawn them into the simulator.
    for placement in placements:
        lumen.add_part(
            name=placement.name,
            definition=TEST_PART_DEFINITION,
            position=placement.pose.world_position + (positional_offset or Vec2.zero()),
            rotation=placement.pose.world_rotation + (rotational_offset or Angle.zero()),
        )

    return placements


def setup_checker(simulator: glimmer.simulator.Simulator) -> Checker:
    checker = Checker(simulator=simulator)
    checker.add_board("board", simulator.lumen.datum_board)
    checker.add_part("part", TEST_PART_DEFINITION)
    return checker


def test_consistency(onfail: OnFailFixture):
    # This is the "test for the test" - it tests with parts that have been *directly* added to the simulator. The
    # goal is to make sure that there aren't unexpected sources of error introduced by the simulator or the process of
    # finding parts, which would cause gremlins for tests that use `Checker`.
    simulator = glimmer.simulator.Simulator()

    placements = setup_placements(simulator)
    checker = setup_checker(simulator)

    result = checker.check_board(
        board_name="board",
        placements=placements,
    )

    onfail(result.save_images)

    assert result.error == 0, "error should be zero since these are all perfectly placed"


def test_drawing():
    simulator = glimmer.simulator.Simulator()

    placements = setup_placements(
        simulator,
        positional_offset=Vec2(0.1, -0.1),
        rotational_offset=Angle(degrees=45),
    )
    checker = setup_checker(simulator)

    result = checker.check_board(
        board_name="board",
        placements=placements,
    )

    assert_images("auto", result.annotated_image)
