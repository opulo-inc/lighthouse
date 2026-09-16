# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.common import protocol_stub as pstub
from glimmer.common.events import Emitter
from glimmer.common.result import Ok
from glimmer.dogfood.app import job
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import rpc
from glimmer.dogfood.common.store.datastore import create_datastore_stub
from glimmer.dogfood.common.store.singleton import MemoryStore

from . import model as m
from .machine import IMachine, create_machine_stub
from .rpc import Check, FeederCheck, create_controllers
from .service import IDatastore, Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def feeders(example_job: job.Job) -> list[job.Feeder]:
    # TODO: Shouldn't the service be able to do this?
    return list(example_job.feeders_for_preflight)


@pytest.fixture
def datastore(example_job: job.Job, feeders: list[job.Feeder]) -> IDatastore:
    return create_datastore_stub(
        IDatastore,
        check=MemoryStore(m.Check.create(feeders=feeders)),
    )


@pytest.fixture
def service(
    machine: IMachine,
    datastore: IDatastore,
    job_service: job.Service,
) -> Service:
    return Service(
        machine=machine,
        datastore=datastore,
        job=job_service,
        on_changed=Emitter(),
        on_done=Emitter(),
    )


@pytest_asyncio.fixture
async def client(service: Service) -> AsyncGenerator[rpc.TestClient]:
    async with rpc.create_test_client(create_controllers(service=service)) as client:
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    check = await client.call("preflight.feeders.get", result_type=Check)

    assert isinstance(check, Check)
    assert check.state == "initial"
    assert check.current_feeder is None
    assert len(check.feeders) == 3
    assert check.is_optional is False


@pytest.mark.asyncio
async def test_check_all_flow(
    client: rpc.TestClient,
    machine: IMachine,
    generated_output: GeneratedOutputFixture,
):
    # Start presence check
    check = await client.call("preflight.feeders.start", result_type=Check)

    assert check.state == "checking_feeders", "should have advanced through to checking the first feeder"
    assert check.current_feeder == "photon:1", "should be checking the first feeder"
    assert all(feeder.is_present is False for feeder in check.feeders), "no feeders should be marked present yet"
    assert all(feeder.is_optional is False for feeder in check.feeders), "all feeders should be required"

    # Save all notified states up to this point
    for n in client.notifications.of_type(type=Check):
        generated_output.save_numbered(n.state, n)

    assert pstub.method(machine.initialize_feeders).was_called is True, (
        "should've invoked machine to initialize feeders"
    )

    feeder_names = [feeder.name for feeder in check.feeders]

    for n, expected_name in enumerate(feeder_names):
        feeder = await client.call("preflight.feeder.get", result_type=FeederCheck)
        assert feeder.name == expected_name
        assert feeder.state == "initial"
        generated_output.save_numbered(f"{check.state}-{n}-{feeder.state}.feeder", feeder)

        pstub.method(machine.check_feeder_presence).return_value = Ok(None)

        feeder = await client.call("preflight.feeder.check_presence", result_type=FeederCheck)

        assert feeder.state == "present"
        assert feeder.is_present is True, "feeder should be marked present after presence check"
        generated_output.save_numbered(f"{check.state}-{n}-{feeder.state}.feeder", feeder)

        feeder = await client.call("preflight.feeder.check_pick_position", result_type=FeederCheck)

        assert feeder.state == "checking_pick_position"
        generated_output.save_numbered(f"{check.state}-{n}-{feeder.state}.feeder", feeder)

        feeder = await client.call("preflight.feeder.adjust_pick_position", dict(position=(n, n * 2, n * 3)))
        generated_output.save_numbered(f"{check.state}-{n}-{feeder.state}.feeder", feeder)

        await client.call("preflight.feeder.confirm_pick_position")

        assert pstub.method(machine.move_nozzle_to_safe_z).call_count == n + 1, (
            "should move nozzle to safe z after each feeder confirmation"
        )

    # All feeders should now be done.
    check = await client.call("preflight.feeders.get", result_type=Check)
    assert check.state == "ready", "should be in ready state after all feeders are done"
    assert check.current_feeder is None, "there should be no current feeder after all are done"
    assert check.is_all_feeders_done is True, "all feeders should be marked done"
    generated_output.save_numbered(check.state, check)

    # Trying to get the current feeder should return None
    assert (await client.call_with_response("preflight.feeder.get")).result is None

    check = await client.call("preflight.feeders.confirm", result_type=Check)

    assert check.state == "done", "check should be done after confirmation"
    assert check.outcome == "completed"
    generated_output.save_numbered(check.state, check)


@pytest.fixture
def confirmed_feeders(
    feeders: list[job.Feeder],
    machine: IMachine,
):
    pstub.method(machine.initialize_feeders).return_value = {feeder.name: Ok(None) for feeder in feeders}

    for feeder in feeders:
        feeder.is_initialized = True
        feeder.is_confirmed = True

    return feeders


@pytest.mark.asyncio
async def test_skip_all_flow(
    client: rpc.TestClient,
    confirmed_feeders: list[job.Feeder],
    generated_output: GeneratedOutputFixture,
):
    check = await client.call("preflight.feeders.start", result_type=Check)
    generated_output.save("optional", check)

    assert check.state == "ready", (
        "should skip directly to ready state if all feeders are present and have pick positions"
    )
    assert check.current_feeder is None, "should not have an active feeder when ready"

    check = await client.call("preflight.feeders.skip")

    assert check.state == "done", "check should be done after skipping"
    assert check.outcome == "skipped"
    assert check.current_feeder is None, "should not have an active feeder after skipping"
    generated_output.save("skipped", check)


@pytest.mark.asyncio
async def test_optional_skip_individual_flow(
    client: rpc.TestClient,
    confirmed_feeders: list[job.Feeder],
    generated_output: GeneratedOutputFixture,
):
    check = await client.call("preflight.feeders.start", result_type=Check)

    assert check.state == "ready"

    check = await client.call("preflight.feeders.start_checking", result_type=Check)

    assert check.state == "checking_feeders"
    assert check.current_feeder == "photon:1"

    # Skip all three feeders individually.
    for n, name in enumerate(feeder.name for feeder in confirmed_feeders):
        feeder = await client.call("preflight.feeder.get", result_type=FeederCheck)
        assert feeder.name == name
        assert feeder.is_optional is True
        generated_output.save(f"optional-{n}-{check.state}", feeder)

        await client.call("preflight.feeder.skip")

    check = await client.call("preflight.feeders.get", result_type=Check)
    assert check.state == "ready", "should be back in ready state after skipping all feeders"
    assert check.current_feeder is None, "should not have an active feeder when ready"

    check = await client.call("preflight.feeders.confirm", result_type=Check)

    assert check.state == "done", "check should be done after confirming"
    assert check.outcome == "completed", "should be completed as long as the whole check wasn't skipped"
