# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest
import pytest_asyncio

from glimmer.dogfood.app.flows import mechanical_home, setup_photon_feeder, visual_home
from glimmer.dogfood.app.preflight import (
    boards,
    feeders,
    fiducial,
    review,
)
from glimmer.dogfood.app.rpc.app import AppState
from glimmer.dogfood.app.wizards.rpc import Wizard, Wizards
from glimmer.dogfood.common.rpc import TestClient

from .conftest import Context, ContextFixtureReturn


@pytest_asyncio.fixture
async def context(context: Context) -> ContextFixtureReturn:
    context.load_config("ring-light-two")
    context.app.load_project("job")
    yield context


async def _get_wizard(client: TestClient) -> Wizard:
    wizards = await client.call("wizards.get", result_type=Wizards)
    assert wizards.current is not None, "there should be a current wizard"
    return wizards.current


@pytest.mark.asyncio
async def test_full_flow(context: Context):
    client = context.client

    result = await client.call("app.get", result_type=AppState)
    assert result.mode == "edit_job", "app should start in edit job mode"

    await client.call("app.start_preflight")

    result = await client.call("app.get", result_type=AppState)
    assert result.mode == "wizard", "app should now be in wizard mode"

    result = await _get_wizard(client)
    assert result.name == "preflight", "current wizard should be the preflight wizard"

    #
    # MECHANICAL HOME
    #

    result = await _get_wizard(client)
    assert result.current_step == "mechanical_home", "should have immediately started mechanical home step"

    result = await client.call("flows.mechanical_home.get", result_type=mechanical_home.rpc.Flow)
    assert result.is_optional is False, "mechanical home should not be optional"
    assert result.state == "prepared", "mechanical home step should have already disabled steppers"

    await client.call("flows.mechanical_home.home")

    result = await client.call("flows.mechanical_home.get", result_type=mechanical_home.rpc.Flow)
    assert result.state == "homed", "should now be homed"

    await client.call("flows.mechanical_home.confirm")

    result = await _get_wizard(client)
    assert result.current_step != "mechanical_home", "should no longer be the current step"
    assert result.steps[0].state == "done", "should be completed"

    assert context.pnp.is_homed(), "PNP should be homed after mechanical home step"

    #
    # VISUAL HOME
    #

    result = await _get_wizard(client)
    assert result.current_step == "visual_home", "should have moved on to visual home step"

    result = await client.call("flows.visual_home.get", result_type=visual_home.rpc.Flow)
    assert result.is_optional is False, "visual home should not be optional"
    assert result.state == "started", "should be at 'started', waiting for the operator to start the step"

    await client.call("flows.visual_home.measure")

    result = await client.call("flows.visual_home.get", result_type=visual_home.rpc.Flow)
    assert result.state == "measured", "should be at 'measured', waiting for the operator to confirm the measurement"

    await client.call("flows.visual_home.confirm_measured")

    result = await _get_wizard(client)
    assert result.current_step != "visual_home", "should no longer be the current step"
    assert result.steps[1].state == "done", "should be completed"

    # Check true state of the PNP after visual home step
    datum_xy = context.simulator.lumen.datum_xy()
    assert context.pnp.is_xy_calibrated(), "PNP should be visually homed after visual home step"
    assert context.pnp.head_position() == datum_xy, "should be at the true position"
    assert context.pnp.state().xy_offset == (0, 0), "should have no x,y offset"

    #
    # FEEDERS
    #

    result = await _get_wizard(client)
    assert result.current_step == "feeders", "should have moved on to feeders step"

    result = await client.call("preflight.feeders.get", result_type=feeders.rpc.Flow)
    assert result.state == "overview", "should be at the overview page"

    # TODO: Test strip feeders as well
    feeder_names = [feeder.name for feeder in context.app.services.feeders.list() if feeder.type == "photon"]

    for name in feeder_names:
        result = await client.call(
            "preflight.feeders.start_checking_feeder",
            params=dict(feeder_name=name),
            result_type=feeders.rpc.Flow,
        )
        assert result.state == "checking_feeder"
        assert result.current_feeder == name

        result = await client.call("flows.setup_photon_feeder.get", result_type=setup_photon_feeder.rpc.Flow)
        assert result.state == "set_address"
        assert result.feeder_name == name

        await client.call("flows.setup_photon_feeder.confirm_address")
        await client.call("flows.setup_photon_feeder.confirm_config")

        # Adjust position and make sure it's saved.
        await client.call("feeders.photon.set_config", dict(feeder_name=name, updates=dict(position=(1, 2, 3))))

        await client.call("flows.setup_photon_feeder.confirm")

        result = await client.call("preflight.feeders.get", result_type=feeders.rpc.Flow)
        assert result.state == "overview", "should have returned to the overview page"

        actual_feeder = context.app.services.feeders.photon.get(name)
        assert actual_feeder is not None
        assert actual_feeder.position == (1, 2, 3), "should have saved the position adjustment"

    await client.call("preflight.feeders.confirm")

    result = await _get_wizard(client)
    assert result.current_step != "feeders", "should no longer be the current step"
    assert result.steps[2].state == "done", "should be completed"

    #
    # BOARDS
    #

    result = await _get_wizard(client)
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

    result = await _get_wizard(client)
    assert result.current_step != "boards", "should no longer be the current step"
    assert result.steps[3].state == "done", "should be completed"

    #
    # REVIEW
    #

    result = await _get_wizard(client)
    assert result.current_step == "review", "should have moved on to review step"

    result = await client.call("preflight.review.get", result_type=review.rpc.Check)
    assert result.state == "ready", "review should start in ready state"

    await client.call("preflight.review.confirm")

    result = await _get_wizard(client)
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

    result = await client.call("flows.mechanical_home.get", result_type=mechanical_home.rpc.Flow)
    assert result.is_optional is True, "mechanical home should be optional when already homed"
    assert result.state == "homed", "should start at homed, since it was previously homed"

    await client.call("flows.mechanical_home.skip")

    result = await client.call("flows.visual_home.get", result_type=visual_home.rpc.Flow)
    assert result.is_optional is True, "visual home should be optional when already visually homed"
    assert result.state == "started", "should start at started, since it was previously visually homed"

    await client.call("flows.visual_home.skip")
    await client.call("wizards.cancel")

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

    result = await client.call("flows.mechanical_home.get", result_type=mechanical_home.rpc.Flow)
    assert result.state == "homed"

    await client.call("flows.mechanical_home.prepare")
    await client.call("flows.mechanical_home.home")
    await client.call("flows.mechanical_home.confirm")

    result = await client.call("flows.visual_home.get", result_type=visual_home.rpc.Flow)
    assert result.is_optional is False, "visual home should not be optional after re-doing mechanical home"
    assert result.state == "started", "should be at started, waiting for the operator to begin measurement"
