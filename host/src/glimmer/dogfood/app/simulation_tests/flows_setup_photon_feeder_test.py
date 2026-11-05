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
from glimmer.dogfood.app.flows.setup_photon_feeder import Outcome, State
from glimmer.dogfood.app.flows.setup_photon_feeder import rpc as flowrpc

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
            "feeders.photon.get", dict(feeder_name=self.feeder_name), result_type=photon.rpc.PhotonFeeder
        )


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

    helper.feeder_name = "photon:new"
    app.services.feeders.photon.add(
        photon.PhotonFeeder(
            name=helper.feeder_name,
        )
    )

    # TODO: app.start_setup_photon_feeder_flow(feeder_name)
    app.services.setup_photon_feeder.reset(helper.feeder_name)

    result = await helper.flow_call("get")
    assert result.state == State.INITIAL

    result = await helper.flow_call("start")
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
    assert result.outcome == Outcome.COMPLETED

    feeder = await helper.get_feeder()
    assert feeder.is_confirmed is True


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

    # TODO: app.start_setup_photon_feeder_flow(feeder_name)
    app.services.setup_photon_feeder.reset(helper.feeder_name)

    result = await helper.flow_call("get")
    assert result.state == State.INITIAL

    result = await helper.flow_call("start")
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
    assert result.outcome == Outcome.COMPLETED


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

    # TODO: app.start_setup_photon_feeder_flow(feeder_name)
    app.services.setup_photon_feeder.reset(helper.feeder_name)

    result = await helper.flow_call("get")
    assert result.state == State.INITIAL

    result = await helper.flow_call("start")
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
    assert result.outcome == Outcome.COMPLETED
