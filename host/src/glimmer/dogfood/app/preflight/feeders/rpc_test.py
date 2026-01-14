# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable

import pytest

from glimmer.common import jsonrpc
from glimmer.common import protocol_stub as pstub
from glimmer.dogfood.app import job
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.app.preflight.check_repository import CheckRepositoryStub
from glimmer.dogfood.common import rpc

from . import model
from .machine import IMachine, create_machine_stub
from .rpc import Check, FeederCheck, setup
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def feeders(example_job: job.RepositoryStub) -> list[job.Feeder]:
    return list(example_job.get().feeders_for_preflight)


@pytest.fixture
def check(feeders: list[job.Feeder]) -> CheckRepositoryStub:
    return CheckRepositoryStub(
        value=model.Check.create(
            feeders=feeders,
        )
    )


@pytest.fixture
def create_service(machine: IMachine, check: CheckRepositoryStub, example_job) -> Callable[[], Service]:
    def factory():
        return Service(
            machine=machine,
            check=check,
            job=example_job,
        )

    return factory


@pytest.fixture
def client(check, create_service) -> rpc.TestClient:
    rpc_service = rpc.TestService()
    setup(
        rpc=rpc_service,
        repository=check,
        create_service=create_service,
    )
    return rpc.TestClient(rpc_service)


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
    example_job: job.RepositoryStub,
    generated_output: GeneratedOutputFixture,
):
    # Start presence check
    check = await client.call("preflight.feeders.start", result_type=Check)

    assert check.state == "checking_feeders", "should have advanced through to checking the first feeder"
    assert check.current_feeder == "photon:1", "should be checking the first feeder"
    assert all(feeder.is_present is False for feeder in check.feeders), "no feeders should be marked present yet"
    assert all(feeder.is_optional is False for feeder in check.feeders), "all feeders should be required"
    generated_output.save(check.state, check, numbered=True)

    assert pstub.method(machine.initialize_feeders).was_called is True, (
        "should've invoked machine to initialize feeders"
    )

    feeder_names = [feeder.name for feeder in check.feeders]

    for n, expected_name in enumerate(feeder_names):
        feeder = await client.call("preflight.feeder.get", result_type=FeederCheck)
        assert feeder.name == expected_name
        assert feeder.state == "initial"
        generated_output.save(f"{check.state}-{n}-{feeder.state}", feeder, numbered=True)

        pstub.method(machine.check_feeder_presence).return_value = True

        feeder = await client.call("preflight.feeder.check_presence", result_type=FeederCheck)

        assert feeder.state == "present"
        assert feeder.is_present is True, "feeder should be marked present after presence check"
        generated_output.save(f"{check.state}-{n}-{feeder.state}", feeder, numbered=True)

        feeder = await client.call("preflight.feeder.check_pick_position", result_type=FeederCheck)

        assert feeder.state == "checking_pick_position"
        generated_output.save(f"{check.state}-{n}-{feeder.state}", feeder, numbered=True)

        check = await client.call("preflight.feeder.adjust_pick_position", dict(position=(n, n * 2, n * 3)))
        generated_output.save(f"{check.state}-{n}-{feeder.state}", feeder, numbered=True)

        await client.call("preflight.feeder.confirm_pick_position")

        assert example_job.save_count_ == n + 1, "job should be saved after each feeder confirmation"

    # All feeders should now be done.
    check = await client.call("preflight.feeders.get", result_type=Check)
    assert check.state == "ready", "should be in ready state after all feeders are done"
    assert check.current_feeder is None, "there should be no current feeder after all are done"
    assert check.is_all_feeders_done is True, "all feeders should be marked done"
    generated_output.save(check.state, check, numbered=True)

    # Trying to get an individual feeder should now raise an error.
    with pytest.raises(jsonrpc.JSONRPCError):
        await client.call_with_response("preflight.feeder.get")

    check = await client.call("preflight.feeders.confirm", result_type=Check)

    assert check.state == "done", "check should be done after confirmation"
    assert check.outcome == "completed"
    generated_output.save(check.state, check, numbered=True)


@pytest.fixture
def confirmed_feeders(
    feeders: list[job.Feeder],
    machine: IMachine,
):
    feeder_names = [feeder.name for feeder in feeders]
    pstub.method(machine.initialize_feeders).return_value = feeder_names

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
        generated_output.save(f"{check.state}-{n}-optional", feeder, numbered=True)

        await client.call("preflight.feeder.skip")

    check = await client.call("preflight.feeders.get", result_type=Check)
    assert check.state == "ready", "should be back in ready state after skipping all feeders"
    assert check.current_feeder is None, "should not have an active feeder when ready"

    check = await client.call("preflight.feeders.confirm", result_type=Check)

    assert check.state == "done", "check should be done after confirming"
    assert check.outcome == "completed", "should be completed as long as the whole check wasn't skipped"
