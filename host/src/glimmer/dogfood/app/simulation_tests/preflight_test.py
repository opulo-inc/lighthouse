# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest
import pytest_asyncio

from glimmer.common.geometry import Vec3
from glimmer.dogfood.app import preflight
from glimmer.dogfood.app.checks import bottom_camera, mechanical_home, primary_nozzle, secondary_nozzle, visual_home
from glimmer.dogfood.app.preflight import (
    boards,
    feeders,
    fiducial,
    review,
)
from glimmer.dogfood.app.rpc.app import AppState

from .conftest import Context, ContextFixtureReturn


@pytest_asyncio.fixture
async def context(context: Context) -> ContextFixtureReturn:
    context.load_config("ring-light-two")
    context.app.load_job("job")
    yield context


@pytest.mark.asyncio
async def test_full_flow(context: Context):
    client = context.client

    result = await client.call("app.get", result_type=AppState)
    assert result.mode == "edit_job", "app should start in edit job mode"

    await client.call("app.start_preflight")

    result = await client.call("app.get", result_type=AppState)
    assert result.mode == "preflight", "app should now be in preflight mode"

    result = await client.call("preflight.get", result_type=preflight.rpc.Preflight)

    #
    # MECHANICAL HOME
    #

    assert result.current_step == "mechanical_home", "should have immediately started mechanical home step"

    result = await client.call("preflight.mechanical_home.get", result_type=mechanical_home.rpc.Check)
    assert result.is_optional is False, "mechanical home should not be optional"
    assert result.state == "prepared", "mechanical home step should have already disabled steppers"

    await client.call("preflight.mechanical_home.home")

    result = await client.call("preflight.mechanical_home.get", result_type=mechanical_home.rpc.Check)
    assert result.state == "homed", "should now be homed"

    await client.call("preflight.mechanical_home.confirm")

    result = await client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step != "mechanical_home", "should no longer be the current step"
    assert result.steps[0].state == "completed", "should be completed"

    assert context.pnp.is_homed(), "PNP should be homed after mechanical home step"

    #
    # VISUAL HOME
    #

    result = await client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step == "visual_home", "should have moved on to visual home step"

    result = await client.call("preflight.visual_home.get", result_type=visual_home.rpc.Check)
    assert result.is_optional is False, "visual home should not be optional"
    assert result.state == "started", "should be at 'started', waiting for the operator to start the step"

    await client.call("preflight.visual_home.measure")

    result = await client.call("preflight.visual_home.get", result_type=visual_home.rpc.Check)
    assert result.state == "measured", "should be at 'measured', waiting for the operator to confirm the measurement"

    await client.call("preflight.visual_home.confirm_measured")

    result = await client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step != "visual_home", "should no longer be the current step"
    assert result.steps[1].state == "completed", "should be completed"

    # Check true state of the PNP after visual home step
    datum_xy = context.simulator.lumen.datum_xy()
    assert context.pnp.is_xy_calibrated(), "PNP should be visually homed after visual home step"
    assert context.pnp.head_position() == datum_xy, "should be at the true position"
    assert context.pnp.state().xy_offset == (0, 0), "should have no x,y offset"

    #
    # PRIMARY NOZZLE
    #

    result = await client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step == "primary_nozzle", "should have moved on to primary nozzle step"

    true_offset = Vec3(context.simulator.lumen.left_nozzle.offset, 0)

    result = await client.call("preflight.primary_nozzle.get", result_type=primary_nozzle.rpc.Check)
    assert result.state == "started", "should have been started"
    assert result.name == "left", "should be for the left nozzle"

    await client.call("preflight.primary_nozzle.move_to_reference")

    result = await client.call("preflight.primary_nozzle.get", result_type=primary_nozzle.rpc.Check)
    assert result.state == "pending", "should be at reference point"
    assert result.offset == true_offset, "should be at the true offset"

    await client.call("preflight.primary_nozzle.confirm")

    result = await client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step != "primary_nozzle", "should no longer be the current step"
    assert result.steps[2].state == "completed", "should be completed"

    saved_offset = context.pnp.settings.nozzles["left"].offset
    assert saved_offset == true_offset.xy, "should have set the offset to the true offset"

    #
    # BOTTOM CAMERA
    #

    result = await client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step == "bottom_camera", "should have moved on to bottom camera step"

    true_position = context.simulator.lumen.bottom_camera_xyz().xy
    true_pixels_per_mm = context.simulator.lumen.bottom_camera.pixels_per_mm

    result = await client.call("preflight.bottom_camera.get", result_type=bottom_camera.rpc.Check)
    assert result.state == "started", "should have been started"

    await client.call("preflight.bottom_camera.measure_position")

    result = await client.call("preflight.bottom_camera.get", result_type=bottom_camera.rpc.Check)
    assert result.state == "position_measured"
    assert result.position.xy == true_position, "should have measured the correct position"

    await client.call("preflight.bottom_camera.confirm_measured_position")

    result = await client.call("preflight.bottom_camera.get", result_type=bottom_camera.rpc.Check)
    assert result.state == "position_confirmed"

    await client.call("preflight.bottom_camera.measure_pixels_per_mm")

    result = await client.call("preflight.bottom_camera.get", result_type=bottom_camera.rpc.Check)
    assert result.state == "pixels_per_mm_measured"
    assert result.pixels_per_mm == true_pixels_per_mm, "should have measured the correct pixels_per_mm"

    await client.call("preflight.bottom_camera.confirm_measured_pixels_per_mm")

    result = await client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step != "bottom_camera", "should no longer be the current step"
    assert result.steps[3].state == "completed", "should be completed"

    assert context.pnp.settings.bottom_camera.position == true_position, (
        "should have set the bottom camera position correctly"
    )
    assert context.pnp.settings.bottom_camera.pixels_per_mm == true_pixels_per_mm, (
        "should have set the bottom camera pixels_per_mm correctly"
    )

    #
    # SECONDARY NOZZLE
    #

    result = await client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step == "secondary_nozzle", "should have moved on to secondary nozzle step"

    true_offset = Vec3(context.simulator.lumen.right_nozzle.offset, 0)

    result = await client.call("preflight.secondary_nozzle.get", result_type=secondary_nozzle.rpc.Check)
    assert result.state == "started", "should have been started"
    assert result.name == "right", "should be for the right nozzle"

    await client.call("preflight.secondary_nozzle.measure")

    result = await client.call("preflight.secondary_nozzle.get", result_type=secondary_nozzle.rpc.Check)
    assert result.state == "measured"
    assert result.offset == true_offset, "should have measured the correct offset"

    await client.call("preflight.secondary_nozzle.confirm_measured")

    result = await client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step != "secondary_nozzle", "should no longer be the current step"
    assert result.steps[4].state == "completed", "should be completed"

    saved_offset = context.pnp.settings.nozzles["right"].offset
    assert saved_offset == true_offset.xy, "should have set the offset to the true offset"

    #
    # FEEDERS
    #

    result = await client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step == "feeders", "should have moved on to feeders step"

    result = await client.call("preflight.feeders.get", result_type=feeders.rpc.Check)
    assert result.state == "checking_feeders", (
        "should have gone through initial -> checking_presence -> checking_feeders"
    )
    assert result.current_feeder == "photon:1", "should be at the first feeder"
    feeder_names = [feeder.feeder.name for feeder in result.feeders]

    def get_job_feeder(name: str):
        with context.app.context() as s:
            job_ = s.job.get()
            return job_.feeders[name]

    for name in feeder_names:
        result = await client.call("preflight.feeder.get", result_type=feeders.rpc.FeederCheck)
        assert result.feeder.name == name, "should be at the correct feeder"
        assert result.state == "present", (
            "should have already checked presence and all feeders are present in the simulator"
        )

        await client.call("preflight.feeder.check_pick_position")
        await client.call("preflight.feeder.adjust_pick_position", dict(position=(1, 2, 3)))
        await client.call("preflight.feeder.confirm_pick_position")

        assert get_job_feeder(name).position == (1, 2, 3), "should have saved the pick position adjustment"

    result = await client.call("preflight.feeders.get", result_type=feeders.rpc.Check)
    assert result.state == "ready", "should now be ready after checking all feeders"

    await client.call("preflight.feeders.confirm")

    result = await client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step != "feeders", "should no longer be the current step"
    assert result.steps[5].state == "completed", "should be completed"

    #
    # BOARDS
    #

    result = await client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step == "boards", "should have moved on to boards step"

    result = await client.call("preflight.boards.get", result_type=boards.rpc.Check)
    assert result.state == "checking_boards", "should have advanced to checking boards"
    assert result.current_board == "ring-light", "should be at the first board"

    # NOTE: There's only one board
    board_names = [board.name for board in result.boards]

    for board_name in board_names:
        result = await client.call("preflight.board.get", result_type=boards.rpc.BoardCheck)
        assert result.name == board_name, "should be at the correct board"
        assert result.state == "checking_fiducials", "should have advanced to checking fiducials"

        fiducial_names = [fiducial.name for fiducial in result.fiducials]

        for fiducial_name in fiducial_names:
            result = await client.call("preflight.fiducial.get", result_type=fiducial.rpc.Check)
            assert result.name == fiducial_name, "should be at the correct fiducial"
            assert result.state == "started"

            await client.call("preflight.fiducial.measure")
            await client.call("preflight.fiducial.confirm_measured")

        result = await client.call("preflight.board.get", result_type=boards.rpc.BoardCheck)
        assert result.state == "ready", "should be ready after measuring all fiducials"

        await client.call("preflight.board.confirm")

        result = await client.call("preflight.boards.get", result_type=boards.rpc.Check)
        assert result.current_board != board_name, "should have advanced to the next board"

    result = await client.call("preflight.boards.get", result_type=boards.rpc.Check)
    assert result.state == "ready", "should be ready after checking all boards"

    await client.call("preflight.boards.confirm")

    result = await client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step != "boards", "should no longer be the current step"
    assert result.steps[6].state == "completed", "should be completed"

    #
    # REVIEW
    #

    result = await client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step == "review", "should have moved on to review step"

    result = await client.call("preflight.review.get", result_type=review.rpc.Check)
    assert result.state == "ready", "review should start in ready state"

    await client.call("preflight.review.confirm")

    result = await client.call("preflight.get", result_type=preflight.rpc.Preflight)
    assert result.current_step is None, "preflight should be complete"
    assert result.is_cancelled is False, "preflight should not have been cancelled"
    assert result.is_done is True, "preflight should be done"
    assert result.outcome == "completed", "preflight should be completed"

    # Check that the app is now in flight
    result = await client.call("app.get", result_type=AppState)
    assert result.mode == "flight", "app should now be in flight mode"


@pytest.mark.asyncio
async def test_optional_homing_flow(context: Context):
    client = context.client

    context.pnp.set_homed()
    context.pnp.set_xy_calibrated()

    await client.call("app.start_preflight")

    result = await client.call("preflight.mechanical_home.get", result_type=mechanical_home.rpc.Check)
    assert result.is_optional is True, "mechanical home should be optional when already homed"
    assert result.state == "homed", "should start at homed, since it was previously homed"

    await client.call("preflight.mechanical_home.skip")

    result = await client.call("preflight.visual_home.get", result_type=visual_home.rpc.Check)
    assert result.is_optional is True, "visual home should be optional when already visually homed"
    assert result.state == "started", "should start at started, since it was previously visually homed"

    await client.call("preflight.visual_home.skip")
    await client.call("preflight.cancel")

    # App should now be back in idle after cancel
    result = await client.call("app.get", result_type=AppState)
    assert result.mode == "edit_job", "app should be idle after cancelling preflight"


@pytest.mark.asyncio
async def test_dependent_homing_flow(context: Context):
    # Like the previous test, but mechanical homing is re-done, which should require visual homing to be repeated.
    client = context.client

    context.pnp.set_homed()
    context.pnp.set_xy_calibrated()

    await client.call("app.start_preflight")

    result = await client.call("preflight.mechanical_home.get", result_type=mechanical_home.rpc.Check)
    assert result.state == "homed"

    await client.call("preflight.mechanical_home.prepare")
    await client.call("preflight.mechanical_home.home")
    await client.call("preflight.mechanical_home.confirm")

    result = await client.call("preflight.visual_home.get", result_type=visual_home.rpc.Check)
    assert result.is_optional is False, "visual home should not be optional after re-doing mechanical home"
    assert result.state == "started", "should be at started, waiting for the operator to begin measurement"
