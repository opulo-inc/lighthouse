# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

import pytest
import pytest_asyncio

from glimmer.common.geometry.vec2 import Vec2
from glimmer.common.geometry.vec3 import Vec3
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.app.feeders import strip
from glimmer.dogfood.app.feeders.strip.rpc import StripFeeder
from glimmer.dogfood.app.flows.setup_strip_feeder import State, StepOutcome
from glimmer.dogfood.app.flows.setup_strip_feeder import rpc as flowrpc
from glimmer.dogfood.app.model import Mode

from .conftest import Context, ContextFixtureReturn


@pytest_asyncio.fixture
async def context(context: Context) -> ContextFixtureReturn:
    context.load_config("ring-light-two")
    context.app.load_project("job")
    context.pnp.set_homed()
    context.pnp.set_xy_calibrated()
    yield context


@dataclass
class Helper:
    context: Context
    feeder_name: str = ""

    async def flow_call(self, method: str, params: dict | None = None) -> flowrpc.Flow:
        return await self.context.client.call(
            f"flows.setup_strip_feeder.{method}", params=params, result_type=flowrpc.Flow
        )

    async def strip_call(self, method: str, params: dict | None = None):
        return await self.context.client.call(f"feeders.strip.{method}", params=params)

    async def get_feeder(self) -> StripFeeder:
        return await self.context.client.call(
            "feeders.strip.get",
            dict(feeder_name=self.feeder_name),
            result_type=StripFeeder,
        )

    def expect_wizard(self, wizard_name: str):
        assert self.context.app.get_state().mode == Mode.WIZARD
        wizard = self.context.app.services.wizards.current
        assert wizard is not None, f"expected {wizard_name}"
        assert wizard.get().name == wizard_name
        return wizard

    def expect_wizard_step(self, wizard_name: str, step_name: str):
        wizard = self.expect_wizard(wizard_name)
        current_step = wizard.get().current_step
        assert current_step is not None, f"expected step {step_name}"
        assert current_step.name == step_name
        return current_step

    def expect_wizard_done(self, wizard_name: str):
        wizard = self.context.app.services.wizards.current
        assert wizard is not None, f"expected {wizard_name}"
        assert wizard.get().is_done, f"expected wizard {wizard_name} to be done"


@pytest.fixture
def helper(context):
    return Helper(context)


@pytest.mark.asyncio
async def test_unconfigured(context: Context, helper: Helper, generated_output: GeneratedOutputFixture):
    # Tests running through a full configuration where the feeder doesn't have *anything* setup yet.

    app = context.app
    app.pnp.move_nozzle_to_bottom_camera("left")

    helper.feeder_name = "strip:new"
    app.services.feeders.strip.add(
        strip.StripFeeder(
            name=helper.feeder_name,
        )
    )

    app.start_setup_strip_feeeder_wizard(helper.feeder_name)

    # Should skip past the homing steps here.
    helper.expect_wizard_step("setup_strip_feeder", "setup_strip_feeder")

    result = await helper.flow_call("get")
    assert result.state == State.STARTED

    feeder = await helper.get_feeder()
    assert feeder.position == app.pnp.nozzle_position("left"), (
        "should have assigned position to the current nozzle position."
    )
    assert feeder.is_configured is False

    # Start moving
    result = await helper.flow_call("move_to_initial")
    assert result.state == State.SET_XY

    # Move
    result = await helper.flow_call("move_xy", params=dict(position=(1, 2)))
    feeder = await helper.get_feeder()
    assert feeder.position == (1, 2, 31.5)

    #  Confirm XY
    result = await helper.flow_call("confirm_xy")
    assert result.state == State.SET_XYZ

    # Move Z
    result = await helper.flow_call("move_xyz", params=dict(position=(3, 4, 50)))
    feeder = await helper.get_feeder()
    assert feeder.position == (3, 4, 50)

    # Confirm Z
    result = await helper.flow_call("confirm_xyz")
    assert result.state == State.SET_CONFIG

    # Set the part
    feeder = await helper.get_feeder()
    assert feeder.part is None, "shouldn't have a part yet"

    await helper.strip_call(
        "set_config",
        params=dict(
            feeder_name=helper.feeder_name,
            updates=dict(part="WS2812B"),
        ),
    )

    feeder = await helper.get_feeder()
    assert feeder.part == "WS2812B"
    assert feeder.validation_errors is not None, "should still not be fully configured"
    assert "part" not in feeder.validation_errors, "should have a valid part now"

    # Set feed options
    await helper.strip_call(
        "set_config",
        dict(
            feeder_name=helper.feeder_name,
            updates=dict(
                step_distance=Vec2(2, -1),
                total=10,
            ),
        ),
    )

    # Confirm the config
    result = await helper.flow_call("confirm_config")
    assert result.state == State.REVIEW

    feeder = await helper.get_feeder()
    assert feeder.validation_errors is None, "should have no validation errors now"
    assert feeder.is_configured, "should now be fully configured"
    assert feeder.is_confirmed is False, "should not be confirmed yet"

    # Confirm
    result = await helper.flow_call("confirm")
    assert result.state == State.DONE
    assert result.outcome == StepOutcome.COMPLETED

    feeder = await helper.get_feeder()
    assert feeder.is_confirmed is True

    # Check that the wizard is no longer active
    helper.expect_wizard_done("setup_strip_wisard")
    assert app.get_state().mode == Mode.EDIT_JOB, "wizard should no longer be active"


@pytest.mark.asyncio
async def test_pre_configured(context: Context, helper: Helper):
    # Tests the case where a feeder is already fully configured, but not yet confirmed

    app = context.app

    helper.feeder_name = "strip:pre"
    app.services.feeders.strip.add(
        strip.StripFeeder(
            name=helper.feeder_name,
            part="WS2812B",
            position=Vec3(1, 2, 3),
            step_distance=Vec2(1, 1),
            total=10,
        )
    )

    app.start_setup_strip_feeeder_wizard(helper.feeder_name)
    helper.expect_wizard_step("setup_strip_feeder", "setup_strip_feeder")

    result = await helper.flow_call("get")
    assert result.state == State.STARTED

    feeder = await helper.get_feeder()
    assert feeder.is_configured is True
    assert feeder.is_confirmed is False

    await helper.flow_call("move_to_initial")
    await helper.flow_call("confirm_xy")
    await helper.flow_call("confirm_xyz")

    # Confirm the config & position
    result = await helper.flow_call("confirm_config")
    assert result.state == State.REVIEW

    # Confirm
    result = await helper.flow_call("confirm")
    assert result.state == State.DONE
    assert result.outcome == StepOutcome.COMPLETED

    # Check that the wizard is no longer active
    helper.expect_wizard_done("setup_strip_feeder")
    assert app.get_state().mode == Mode.EDIT_JOB, "wizard should no longer be active"


@pytest.mark.asyncio
async def test_pre_confirmd(context: Context, helper: Helper):
    # Tests the case where a feeder is already confirmed.

    app = context.app
    helper.feeder_name = "strip:pre"
    app.services.feeders.strip.add(
        strip.StripFeeder(
            name=helper.feeder_name,
            part="WS2812B",
            position=Vec3(1, 2, 3),
            step_distance=Vec2(1, 1),
            total=10,
            is_confirmed=True,
        )
    )

    app.start_setup_strip_feeeder_wizard(helper.feeder_name)
    helper.expect_wizard_step("setup_strip_feeder", "setup_strip_feeder")

    result = await helper.flow_call("get")
    assert result.state == State.STARTED

    feeder = await helper.get_feeder()
    assert feeder.is_configured is True
    assert feeder.is_confirmed is True

    await helper.flow_call("move_to_initial")
    await helper.flow_call("confirm_xy")
    await helper.flow_call("confirm_xyz")

    # Confirm the config & position
    result = await helper.flow_call("confirm_config")
    assert result.state == State.REVIEW

    # Confirm
    result = await helper.flow_call("confirm")
    assert result.state == State.DONE
    assert result.outcome == StepOutcome.COMPLETED

    # Check that the wizard is no longer active
    helper.expect_wizard_done("setup_strip_feeder")
    assert app.get_state().mode == Mode.EDIT_JOB, "wizard should no longer be active"


@pytest.mark.asyncio
async def test_not_homed(context: Context, helper: Helper):
    app = context.app

    helper.feeder_name = "strip:pre"
    app.services.feeders.strip.add(
        strip.StripFeeder(
            name=helper.feeder_name,
            part="WS2812B",
            position=Vec3(1, 2, 3),
            step_distance=Vec2(1, 1),
            total=10,
            is_confirmed=True,
        )
    )

    app.pnp.clear_homed()
    app.pnp.clear_xy_calibrated()

    app.start_setup_strip_feeeder_wizard(helper.feeder_name)

    # Should require mechanical homing now
    helper.expect_wizard_step("setup_strip_feeder", "mechanical_home")

    result = await helper.flow_call("get")
    assert result.state == State.INITIAL, "should be at initial state, since the homing steps aren't done yet"

    await context.client.call("flows.mechanical_home.prepare")
    await context.client.call("flows.mechanical_home.home")
    await context.client.call("flows.mechanical_home.confirm")
    await context.client.call("flows.visual_home.move_to_initial")
    await context.client.call("flows.visual_home.measure")
    await context.client.call("flows.visual_home.confirm_measured")

    # Now it should be at the feeder step
    result = await helper.flow_call("get")
    assert result.state == State.STARTED

    await helper.flow_call("move_to_initial")
    await helper.flow_call("confirm_xy")
    await helper.flow_call("confirm_xyz")
    await helper.flow_call("confirm_config")
    await helper.flow_call("confirm")

    # Check that the wizard is no longer active
    helper.expect_wizard_done("setup_strip_feeder")
    assert app.get_state().mode == Mode.EDIT_JOB, "wizard should no longer be active"


@pytest.mark.asyncio
async def test_cancel_and_start_again(context: Context, helper: Helper):
    app = context.app

    helper.feeder_name = "strip:pre"
    app.services.feeders.strip.add(
        strip.StripFeeder(
            name=helper.feeder_name,
            part="WS2812B",
            position=Vec3(1, 2, 3),
            step_distance=Vec2(1, 1),
            total=10,
            is_confirmed=True,
        )
    )

    app.start_setup_strip_feeeder_wizard(helper.feeder_name)
    helper.expect_wizard_step("setup_strip_feeder", "setup_strip_feeder")

    await context.client.call("wizards.cancel")

    # Check that the wizard is no longer active
    # helper.expect_wizard_done("setup_strip_feeder")
    assert app.get_state().mode == Mode.EDIT_JOB, "wizard should no longer be active"

    app.start_setup_strip_feeeder_wizard(helper.feeder_name)
    helper.expect_wizard_step("setup_strip_feeder", "setup_strip_feeder")
