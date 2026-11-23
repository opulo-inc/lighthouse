# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass

import pytest
import pytest_asyncio

from glimmer.common.result import is_ok
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.app.feeders import photon
from glimmer.dogfood.app.feeders.photon.rpc import PhotonFeeder
from glimmer.dogfood.app.flows.setup_photon_feeder import State, StepOutcome
from glimmer.dogfood.app.flows.setup_photon_feeder import rpc as flowrpc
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
            f"flows.setup_photon_feeder.{method}", params=params, result_type=flowrpc.Flow
        )

    async def photon_call(self, method: str, params: dict | None = None):
        return await self.context.client.call(f"feeders.photon.{method}", params=params)

    async def get_feeder(self) -> PhotonFeeder:
        return await self.context.client.call(
            "feeders.photon.get",
            dict(feeder_name=self.feeder_name),
            result_type=photon.rpc.PhotonFeeder,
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
    # - Start
    # - Set address -> update address -> confirm address
    # - Set part -> update part -> confirm part
    # - Set position -> move -> confirm position
    # - Review -> confirm
    # - Done

    app = context.app
    app.pnp.move_nozzle_to_bottom_camera("left")

    helper.feeder_name = "photon:new"
    app.services.feeders.photon.add(
        photon.PhotonFeeder(
            name=helper.feeder_name,
        )
    )

    app.start_setup_photon_feeeder_wizard(helper.feeder_name)

    # Should skip past the homing steps here.
    helper.expect_wizard_step("setup_photon_feeder", "setup_photon_feeder")

    result = await helper.flow_call("get")
    assert result.state == State.SET_ADDRESS

    feeder = await helper.get_feeder()
    assert feeder.address is None, "should not have an address yet"
    assert feeder.is_present is False
    assert feeder.presence_result is None, "presence shouldn't have been checked yet"

    # Update the address, it should cause a presence check
    result = await helper.flow_call("update_address", params=dict(address=5))
    assert result.state == State.SET_ADDRESS

    feeder = await helper.get_feeder()
    assert feeder.address == 5
    assert feeder.is_present is True
    assert is_ok(feeder.presence_result)

    # Confirm the address
    result = await helper.flow_call("confirm_address")

    # Set the part
    assert result.state == State.SET_CONFIG
    feeder = await helper.get_feeder()
    assert feeder.part is None, "shouldn't have a part yet"
    assert feeder.position == app.pnp.nozzle_position("left"), (
        "should have assigned the nozzle's current position as default"
    )

    # TODO: Every call through photon RPC represents a "leak" in the abstraction provided by the flow. Is it worthwhile
    # to make proxy methods on the Flow for these photon calls? It could be helpful in informing the client the exact
    # screen/messages to show, since Flow could keep track of validation errors and such. Flow could also do this by
    # listening to changes on the feeder itself.
    await helper.photon_call(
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

    # Move the nozzle
    result = await helper.flow_call("move", params=dict(position=(1, 2, 3)))
    assert result.state == State.SET_CONFIG

    feeder = await helper.get_feeder()
    assert feeder.position == (1, 2, 3), "should now have a position"

    # Set feed options
    await helper.photon_call(
        "set_config",
        dict(
            feeder_name=helper.feeder_name,
            updates=dict(
                feed_distance_mm=4,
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
    helper.expect_wizard_done("setup_photon_feeder")
    assert app.get_state().mode == Mode.EDIT_JOB, "wizard should no longer be active"


@pytest.mark.asyncio
async def test_pre_configured(context: Context, helper: Helper):
    # Tests the case where a feeder is already fully configured, but hasn't had its presence check and is not yet confirmed.
    # Should go:
    # - Start
    # - Set address -> confirm (re-checks presence)
    # - Set part -> confirm part
    # - Set position -> confirm position
    # - Review -> confirm
    # - Done

    app = context.app

    helper.feeder_name = "photon:1"

    app.start_setup_photon_feeeder_wizard(helper.feeder_name)
    helper.expect_wizard_step("setup_photon_feeder", "setup_photon_feeder")

    result = await helper.flow_call("get")
    assert result.state == State.SET_ADDRESS

    feeder = await helper.get_feeder()
    assert feeder.address is not None
    assert feeder.is_present is False
    assert feeder.presence_result is None

    # Update the address, it should cause a presence check
    result = await helper.flow_call("update_address", params=dict(address=feeder.address))
    assert result.state == State.SET_ADDRESS

    feeder = await helper.get_feeder()
    assert feeder.address is not None
    assert feeder.is_present is True
    assert is_ok(feeder.presence_result)

    # Confirm the address
    result = await helper.flow_call("confirm_address")
    assert result.state == State.SET_CONFIG

    feeder = await helper.get_feeder()
    assert feeder.part is not None, "should already have a part"
    assert feeder.position is not None, "should already have a position"

    # Confirm the config & position
    result = await helper.flow_call("confirm_config")
    assert result.state == State.REVIEW

    # Confirm
    result = await helper.flow_call("confirm")
    assert result.state == State.DONE
    assert result.outcome == StepOutcome.COMPLETED

    # Check that the wizard is no longer active
    helper.expect_wizard_done("setup_photon_feeder")
    assert app.get_state().mode == Mode.EDIT_JOB, "wizard should no longer be active"


@pytest.mark.asyncio
async def test_pre_confirmd(context: Context, helper: Helper):
    # Tests the case where a feeder is already confirmed.
    # Should go:
    # - Start
    # - Set address -> confirm (re-checks presence)
    # - Set part -> confirm part
    # - Set position -> confirm position
    # - Review -> confirm
    # - Done

    app = context.app

    helper.feeder_name = "photon:1"

    app.start_setup_photon_feeeder_wizard(helper.feeder_name)
    helper.expect_wizard_step("setup_photon_feeder", "setup_photon_feeder")

    result = await helper.flow_call("get")
    assert result.state == State.SET_ADDRESS

    feeder = await helper.get_feeder()
    assert feeder.address is not None
    assert feeder.is_present is False
    assert feeder.presence_result is None

    # Update the address, it should cause a presence check
    result = await helper.flow_call("update_address", params=dict(address=feeder.address))
    assert result.state == State.SET_ADDRESS

    feeder = await helper.get_feeder()
    assert feeder.address is not None
    assert feeder.is_present is True
    assert is_ok(feeder.presence_result)

    # Confirm the address
    result = await helper.flow_call("confirm_address")
    assert result.state == State.SET_CONFIG

    # Confirm the config & position
    result = await helper.flow_call("confirm_config")
    assert result.state == State.REVIEW

    # Confirm
    result = await helper.flow_call("confirm")
    assert result.state == State.DONE
    assert result.outcome == StepOutcome.COMPLETED

    # Check that the wizard is no longer active
    helper.expect_wizard_done("setup_photon_feeder")
    assert app.get_state().mode == Mode.EDIT_JOB, "wizard should no longer be active"


@pytest.mark.asyncio
async def test_not_homed(context: Context, helper: Helper):
    app = context.app

    helper.feeder_name = "photon:1"

    app.pnp.clear_homed()
    app.pnp.clear_xy_calibrated()

    app.start_setup_photon_feeeder_wizard(helper.feeder_name)

    # Should require mechanical homing now
    helper.expect_wizard_step("setup_photon_feeder", "mechanical_home")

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
    assert result.state == State.SET_ADDRESS

    feeder = await helper.get_feeder()
    await helper.flow_call("update_address", params=dict(address=feeder.address))
    await helper.flow_call("confirm_address")
    await helper.flow_call("confirm_config")
    await helper.flow_call("confirm")

    # Check that the wizard is no longer active
    helper.expect_wizard_done("setup_photon_feeder")
    assert app.get_state().mode == Mode.EDIT_JOB, "wizard should no longer be active"


@pytest.mark.asyncio
async def test_cancel_and_start_again(context: Context, helper: Helper):
    app = context.app

    helper.feeder_name = "photon:1"

    app.start_setup_photon_feeeder_wizard(helper.feeder_name)
    helper.expect_wizard_step("setup_photon_feeder", "setup_photon_feeder")

    await context.client.call("wizards.cancel")

    # Check that the wizard is no longer active
    # helper.expect_wizard_done("setup_photon_feeder")
    assert app.get_state().mode == Mode.EDIT_JOB, "wizard should no longer be active"

    app.start_setup_photon_feeeder_wizard(helper.feeder_name)
    helper.expect_wizard_step("setup_photon_feeder", "setup_photon_feeder")
