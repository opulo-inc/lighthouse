# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from types import EllipsisType

import numpy as np
import pytest

from glimmer.common import resources
from glimmer.common.geometry import Vec2
from glimmer.dogfood.core.flight_simulation import FlightSimulation
from glimmer.dogfood.models.flight import ProgressMessage as M
from glimmer.dogfood.models.flight import assert_progress as flight_assert_progress

from ._test_helpers import ActivityFactoryFixture
from .flight_activity import FlightActivity


def assert_progress(
    activity: FlightActivity,
    match_message: str,
    **match_context: str | EllipsisType,
):
    __tracebackhide__ = True
    return flight_assert_progress(
        activity.get_ui_state(),
        match_message=match_message,
        match_context=match_context,
    )


@pytest.mark.slow
def test_flight_workflow_single_placement(activity_factory: ActivityFactoryFixture):
    config_path = resources.path("configs/ftp")

    # Setup the simulator for testing the full job. This adds the board and feeders to the simulator among other things.
    # The simulator config file sets up the board and feeder positions to match the rough positions in the job config,
    # so we can skip the preflight workflow.
    flight_sim = FlightSimulation.load(simulator=activity_factory.simulator, path=config_path / "simulator.toml")

    # Setup the context and start the activity.
    context = activity_factory.create_context(config_path)
    context.initialize_feeders()

    pnp = context.lumen.pnp
    pnp.set_homed()
    pnp.set_xy_calibrated()

    activity = activity_factory.create_activity(FlightActivity)

    assert_progress(
        activity,
        M.on_board,
        board_name="ftp",
    )
    activity.answer_prompt()
    assert_progress(
        activity,
        M.on_placement,
        board_name="ftp",
        placement_reference="D1",
    )
    activity.answer_prompt()
    assert_progress(
        activity,
        M.feeding_part,
        board_name="ftp",
        placement_reference="D1",
        part_name="LED_1",
        nozzle="left",
    )
    activity.answer_prompt()
    assert_progress(
        activity,
        M.picking_part,
        board_name="ftp",
        placement_reference="D1",
        part_name="LED_1",
        nozzle="left",
        pick_xyz=...,
    )
    activity.answer_prompt()
    assert_progress(
        activity,
        M.visually_aligning_part,
        board_name="ftp",
        placement_reference="D1",
        part_name="LED_1",
        nozzle="left",
    )

    # Should prompt the user to check the alignment
    activity.answer_prompt()
    assert_progress(
        activity,
        M.confirm_visual_align,
        board_name="ftp",
        placement_reference="D1",
        part_name="LED_1",
        nozzle="left",
    )
    uistate = activity.get_ui_state()
    assert uistate.jogger

    # After confirming, should move to placing the part.
    activity.answer_prompt("confirm")
    assert_progress(
        activity,
        M.placing_part,
        board_name="ftp",
        placement_reference="D1",
        part_name="LED_1",
        nozzle="left",
    )

    # Continuing now will go to the next part.
    activity.answer_prompt()
    assert_progress(
        activity,
        M.on_placement,
        board_name="ftp",
        placement_reference="D2",
    )

    # Check simulator state and make sure a part was grabbed and placed.
    board = context.job.boards["ftp"]
    parts_and_poses = [
        ("LED_1", board.get_local_placement_pose("D1")),
    ]

    result = flight_sim.check_board_placements(
        "ftp",
        parts_and_poses,
    )

    result.assert_self()
    # result.save_images()

    # Check the job report

    # should have: board start, placement start, feed, pick, align, place, placement finish
    assert len(context.job.report.timeline) == 7


@pytest.mark.slow
def test_flight_workflow_single_placement_manual_align(activity_factory: ActivityFactoryFixture):
    config_path = resources.path("configs/ftp")
    flight_sim = FlightSimulation.load(simulator=activity_factory.simulator, path=config_path / "simulator.toml")
    context = activity_factory.create_context(config_path)
    context.initialize_feeders()
    pnp = context.lumen.pnp
    pnp.set_homed()
    pnp.set_xy_calibrated()
    activity = activity_factory.create_activity(FlightActivity)

    # Skip forward until the alignment confirmation
    assert_progress(activity, M.on_board)
    activity.answer_prompt()
    assert_progress(activity, M.on_placement)
    activity.answer_prompt()
    assert_progress(activity, M.feeding_part)
    activity.answer_prompt()
    assert_progress(activity, M.picking_part)
    activity.answer_prompt()
    assert_progress(activity, M.visually_aligning_part)

    # Should prompt the user to check the alignment
    activity.answer_prompt()
    assert_progress(
        activity,
        M.confirm_visual_align,
        board_name="ftp",
        placement_reference="D1",
        part_name="LED_1",
        nozzle="left",
    )

    activity.jog_xyr(xy=pnp.nozzle_position("left").xy + Vec2(4, 4), r=45)

    # After confirming, should capture the pose manually
    activity.answer_prompt("manual")

    assert_progress(activity, M.placing_part)
    activity.answer_prompt()

    # Check simulator state and make sure a part was grabbed and placed.
    board = context.job.boards["ftp"]
    parts_and_poses = [
        ("LED_1", board.get_local_placement_pose("D1")),
    ]

    result = flight_sim.check_board_placements(
        "ftp",
        parts_and_poses,
    )
    assert np.sum(result.error()) >= 1, "should fail placement because of manually setting the pose"


@pytest.mark.slow
@pytest.mark.parametrize("config_name", ["ftp", "ring-light"])
def test_flight_workflow_full_job(config_name: str, activity_factory: ActivityFactoryFixture):
    config_path = resources.path(f"configs/{config_name}")

    # Setup the simulator for testing the full job. This adds the board and feeders to the simulator among other things.
    # The simulator config file sets up the board and feeder positions to match the rough positions in the job config,
    # so we can skip the preflight workflow.
    flight_sim = FlightSimulation.load(simulator=activity_factory.simulator, path=config_path / "simulator.toml")

    # Setup the context and start the activity.
    context = activity_factory.create_context(config_path)
    context.initialize_feeders()

    pnp = context.lumen.pnp
    pnp.set_homed()
    pnp.set_xy_calibrated()

    activity = activity_factory(FlightActivity)

    # Check that the flight work has started.
    assert_progress(activity, M.on_board, board_name=config_name)

    # Continue the job all the way until the end.
    while not (uistate := activity.get_ui_state()).complete:
        activity.answer_prompt("continue" if "continue" in (uistate.prompt.options or []) else "confirm")

    # Check placements.

    board = context.job.boards[config_name]
    parts_and_placements = [(p.part.name, p.local_pose) for p in board.placeable_placements.values()]

    result = flight_sim.check_board_placements(
        config_name,
        parts_and_placements,
    )

    result.save_images()
    result.assert_self()
