# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Generator

import pytest

from glimmer.common.itertools_ext import unique_justseen
from glimmer.common.timeout import Timeout
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import lifespan, rpc

from .machine import IMachine, create_machine_stub
from .repository import Repository
from .rpc import Flight, setup
from .runner import Runner
from .service import Service

# NOTE: Most of these tests are simplified versions of those in runner_test.py and service_test. They mostly serve
# to exercise the RPC layer and generate usable example data for the client.


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def repository(example_job) -> Repository:
    repository = Repository(job=example_job)
    repository.new()
    return repository


@pytest.fixture
def service(repository: Repository, machine: IMachine) -> Service:
    return Service(
        flight=repository,
        machine=machine,
    )


@pytest.fixture
def runner(service: Service) -> Generator[Runner]:
    runner = Runner(
        create_flight=lambda: service,
    )

    with lifespan.enter(runner):
        yield runner


@pytest.fixture
def client(repository: Repository, runner: Runner) -> rpc.TestClient:
    rpc_service = rpc.TestService()
    setup(
        rpc=rpc_service,
        runner=runner,
        repository=repository,
    )
    return rpc.TestClient(rpc_service)


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    flight = await client.call("flight.get", result_type=Flight)
    assert flight.state == "not_started"
    assert flight.last_action is None
    assert flight.next_action is not None
    assert flight.next_action.action == "start_flight"

    generated_output.save("initial", flight)

    await client.call("flight.advance")
    flight = await client.call("flight.get", result_type=Flight)
    generated_output.save("after-advance-1", flight)


async def wait_state(client: rpc.TestClient, *states: str) -> Flight:
    timeout = Timeout(1)
    while True:
        flight = await client.call("flight.get", result_type=Flight)
        if flight.state in states:
            return flight
        timeout.check()


@pytest.mark.asyncio
async def test_autonomous(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    await client.call("flight.resume")

    flight = await wait_state(client, "done")

    assert flight.state == "done"
    assert flight.outcome == "completed"

    events = unique_justseen(client.notifications.pluck(type=Flight))
    for n, event in enumerate(events):
        suffix = "-".join(
            (
                event.last_action.type if event.last_action else "none",
                event.next_action.action if event.next_action else "none",
            ),
        )
        generated_output.save(f"autonomous-{n:02}-{suffix}", event)
