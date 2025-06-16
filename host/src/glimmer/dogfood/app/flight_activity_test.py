# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from types import EllipsisType

import pytest

from glimmer.common import resources
from glimmer.dogfood.core.flight_simulation import FlightSimulation

from ._test_helpers import ActivityFactoryFixture
from .flight_activity import FlightActivity
from .flight_workflow import ProgressMessage
from .flight_workflow import assert_progress as assert_flight_progress


def assert_progress(
    activity: FlightActivity,
    match_message: str,
    **match_context: str | EllipsisType,
):
    __tracebackhide__ = True
    return assert_flight_progress(
        activity.get_progress(),
        match_message=match_message,
        match_context=match_context,
    )


def test_flight_workflow_single_placement(activity_factory: ActivityFactoryFixture):
    config_path = resources.path("configs/ftp")

    # Setup the simulator for testing the full job. This adds the board and feeders to the simulator among other things.
    # The simulator config file sets up the board and feeder positions to match the rough positions in the job config,
    # so we can skip the preflight workflow.
    flight_sim = FlightSimulation.create_from_tomldata(
        simulator=activity_factory.simulator, tomldata=resources.read_toml(config_path / "simulation.toml")
    )
    flight_sim.setup_simulator()

    # Setup the context and start the activity.
    context = activity_factory.create_context(config_path)

    pnp = context.lumen.pnp
    pnp.set_homed()
    pnp.set_xy_calibrated()

    activity = activity_factory.create_activity(FlightActivity)

    assert_progress(
        activity,
        ProgressMessage.on_board,
        board_name="ftp",
    )
    activity.advance()
    assert_progress(
        activity,
        ProgressMessage.on_placement,
        board_name="ftp",
        placement_reference="D1",
    )
    activity.advance()
    assert_progress(
        activity,
        ProgressMessage.feeding_part,
        board_name="ftp",
        placement_reference="D1",
        part_name="LED_1",
        nozzle="left",
    )
    activity.advance()
    assert_progress(
        activity,
        ProgressMessage.picking_part,
        board_name="ftp",
        placement_reference="D1",
        part_name="LED_1",
        nozzle="left",
        pick_xyz=...,
    )
    activity.advance()
    assert_progress(
        activity,
        ProgressMessage.visually_aligning_part,
        board_name="ftp",
        placement_reference="D1",
        part_name="LED_1",
        nozzle="left",
    )
    activity.advance()
    assert_progress(
        activity,
        ProgressMessage.placing_part,
        board_name="ftp",
        placement_reference="D1",
        part_name="LED_1",
        nozzle="left",
    )

    # Continuing now will go to the next part.
    activity.advance()
    assert_progress(
        activity,
        ProgressMessage.on_placement,
        board_name="ftp",
        placement_reference="D2",
    )

    # Check simulator state and make sure a part was grabbed and placed.
    board_config = context.config.job.boards["ftp"]
    parts_and_poses = [
        ("LED_1", board_config.placements["D1"].local_pose()),
    ]

    result = flight_sim.check_board_placements(
        "ftp",
        parts_and_poses,
    )

    result.assert_self()
    result.save_images()

    # Check the job report

    # should have: board start, placement start, feed, pick, align, place, placement finish
    assert len(context.job_report.timeline) == 7


@pytest.mark.parametrize("config_name", ["ftp", "ring-light"])
def test_flight_workflow_full_job(config_name: str, activity_factory: ActivityFactoryFixture):
    config_path = resources.path(f"configs/{config_name}")

    # Setup the simulator for testing the full job. This adds the board and feeders to the simulator among other things.
    # The simulator config file sets up the board and feeder positions to match the rough positions in the job config,
    # so we can skip the preflight workflow.
    flight_sim = FlightSimulation.create_from_tomldata(
        simulator=activity_factory.simulator, tomldata=resources.read_toml(config_path / "simulation.toml")
    )
    flight_sim.setup_simulator()

    # Setup the context and start the activity.
    context = activity_factory.create_context(config_path)

    pnp = context.lumen.pnp
    pnp.set_homed()
    pnp.set_xy_calibrated()

    activity = activity_factory(FlightActivity)

    # Check that the flight work has started.
    assert_progress(activity, ProgressMessage.on_board, board_name=config_name)

    # Continue the job all the way until the end.
    while True:
        status = activity.advance()
        assert status is not None
        if status.message == ProgressMessage.done:
            break

    # Check placements.

    board_config = context.config.job.boards[config_name]
    parts_and_placements = [
        (p.part, p.local_pose()) for p in board_config.placeable_placements().values() if p.part is not None
    ]

    result = flight_sim.check_board_placements(
        config_name,
        parts_and_placements,
    )

    result.save_images()
    result.assert_self()
