# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.common import protocol_stub as pstub
from glimmer.dogfood.app import feeders, service_context
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.app.feeders.photon import IPhotonIO
from glimmer.dogfood.common import rpc
from glimmer.photonio.types import PhotonNoReplyError

from .machine import IMachine, create_machine_stub
from .rpc import Check, FeederCheck, create_controllers
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def service(
    machine: IMachine,
    feeders_service: feeders.Service,
) -> Service:
    svc = Service(
        machine=machine,
        feeders_svc=feeders_service,
    )
    svc.reset()
    return svc


@pytest_asyncio.fixture
async def client(service: Service) -> AsyncGenerator[rpc.TestClient]:
    async with rpc.create_test_client(
        create_controllers(
            ctx=service_context.create_passthrough(service),
            ro_ctx=service_context.create_passthrough(service),
        )
    ) as client:
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    check = await client.call("feeders.get", result_type=Check)

    assert isinstance(check, Check)
    assert check.state == "initial"
    assert check.current_feeder is None
    assert len(check.feeders) == 3
    assert check.is_optional is False


@pytest.mark.asyncio
async def test_check_all_flow(
    client: rpc.TestClient,
    machine: IMachine,
    photonio_stub: IPhotonIO,
    generated_output: GeneratedOutputFixture,
):
    photonio_initialize_stub = pstub.method(photonio_stub.initialize)
    photonio_initialize_stub.side_effect = PhotonNoReplyError(summary="stub error")

    # Start presence check
    check = await client.call("feeders.start", result_type=Check)

    assert check.state == "checking_feeders", "should have advanced through to checking the first feeder"
    assert check.current_feeder == "photon:1", "should be checking the first feeder"
    assert all(feeder.is_present is False for feeder in check.feeders), "no feeders should be marked present yet"
    assert all(feeder.is_optional is False for feeder in check.feeders), "all feeders should be required"

    # Save all notified states up to this point
    for n in client.notifications.of_type(type=Check):
        generated_output.save_numbered(n.state, n)

    assert pstub.method(photonio_stub.initialize).was_called is True, "should've tried to initialize feeders"

    feeder_names = [feedercheck.name for feedercheck in check.feeders]

    for n, expected_name in enumerate(feeder_names):
        feedercheck = await client.call("feeder.get", result_type=FeederCheck)
        assert feedercheck.name == expected_name
        assert feedercheck.state == "not_present"
        generated_output.save_numbered(f"{check.state}-{n}-{feedercheck.state}.feeder", feedercheck)

        photonio_initialize_stub.side_effect = None
        photonio_initialize_stub.return_value = None

        feedercheck = await client.call("feeder.check_presence", result_type=FeederCheck)

        assert feedercheck.state == "present"
        assert feedercheck.is_present is True, "feeder should be marked present after presence check"
        generated_output.save_numbered(f"{check.state}-{n}-{feedercheck.state}.feeder", feedercheck)

        feedercheck = await client.call("feeder.check_pick_position", result_type=FeederCheck)

        assert feedercheck.state == "checking_pick_position"
        generated_output.save_numbered(f"{check.state}-{n}-{feedercheck.state}.feeder", feedercheck)

        feedercheck = await client.call("feeder.adjust_pick_position", dict(position=(n, n * 2, n * 3)))
        generated_output.save_numbered(f"{check.state}-{n}-{feedercheck.state}.feeder", feedercheck)

        await client.call("feeder.confirm_pick_position")

        assert pstub.method(machine.move_nozzle_to_safe_z).call_count == n + 1, (
            "should move nozzle to safe z after each feeder confirmation"
        )

    # All feeders should now be done.
    check = await client.call("feeders.get", result_type=Check)
    assert check.state == "ready", "should be in ready state after all feeders are done"
    assert check.current_feeder is None, "there should be no current feeder after all are done"
    assert check.is_all_feeders_done is True, "all feeders should be marked done"
    generated_output.save_numbered(check.state, check)

    # Trying to get the current feeder should return None
    assert (await client.call_with_response("feeder.get")).result is None

    check = await client.call("feeders.confirm", result_type=Check)

    assert check.state == "done", "check should be done after confirmation"
    assert check.outcome == "completed"
    generated_output.save_numbered(check.state, check)


@pytest.fixture
def confirmed_feeders(
    feeders_service: feeders.Service,
    photonio_stub: IPhotonIO,
):
    photonio_initialize_stub = pstub.method(photonio_stub.initialize)
    photonio_initialize_stub.side_effect = None
    photonio_initialize_stub.return_value = None

    feeders = [f for f in feeders_service.photon.list() if f.is_enabled]

    for feeder in feeders:
        feeders_service.photon.check_presence(feeder.name)
        feeders_service.photon.confirm(feeder.name)
        assert feeder.is_ready

    return feeders


@pytest.mark.asyncio
async def test_skip_all_flow(
    service: Service,
    client: rpc.TestClient,
    confirmed_feeders,
    generated_output: GeneratedOutputFixture,
):
    service.reset()

    check = await client.call("feeders.start", result_type=Check)
    generated_output.save("optional", check)

    assert check.state == "ready", (
        "should skip directly to ready state if all feeders are present and have pick positions"
    )
    assert check.current_feeder is None, "should not have an active feeder when ready"

    check = await client.call("feeders.skip")

    assert check.state == "done", "check should be done after skipping"
    assert check.outcome == "skipped"
    assert check.current_feeder is None, "should not have an active feeder after skipping"
    generated_output.save("skipped", check)


@pytest.mark.asyncio
async def test_optional_skip_individual_flow(
    client: rpc.TestClient,
    confirmed_feeders: list[feeders.PhotonFeeder],
    generated_output: GeneratedOutputFixture,
):
    check = await client.call("feeders.start", result_type=Check)

    assert check.state == "ready"

    check = await client.call("feeders.start_checking", result_type=Check)

    assert check.state == "checking_feeders"
    assert check.current_feeder == "photon:1"

    # Skip all three feeders individually.
    for n, name in enumerate(feeder.name for feeder in confirmed_feeders):
        feeder = await client.call("feeder.get", result_type=FeederCheck)
        assert feeder.name == name
        assert feeder.is_optional is True
        generated_output.save(f"optional-{n}-{check.state}", feeder)

        await client.call("feeder.skip")

    check = await client.call("feeders.get", result_type=Check)
    assert check.state == "ready", "should be back in ready state after skipping all feeders"
    assert check.current_feeder is None, "should not have an active feeder when ready"

    check = await client.call("feeders.confirm", result_type=Check)

    assert check.state == "done", "check should be done after confirming"
    assert check.outcome == "completed", "should be completed as long as the whole check wasn't skipped"
