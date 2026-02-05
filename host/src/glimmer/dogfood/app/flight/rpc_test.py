# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from dataclasses import replace

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry.angle import Angle
from glimmer.common.geometry.vec3 import Vec3
from glimmer.common.itertools_ext import unique_justseen
from glimmer.common.result import Err, Ok
from glimmer.common.timeout import Timeout
from glimmer.dogfood.app import feeders, job
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import lifespan, rpc

from . import models
from .machine import IMachine, create_machine_stub
from .rpc import Flight, setup
from .runner import Runner
from .service import Service
from .store import StoreStub

# NOTE: Most of these tests are simplified versions of those in runner_test.py and service_test.py. They mostly serve
# to exercise the RPC layer and generate usable example data for the client.


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def store(example_job: job.Job) -> StoreStub:
    store = StoreStub(
        job_=example_job,
        flight_=models.Flight(job=example_job),
    )
    return store


@pytest.fixture
def service(store: StoreStub, machine: IMachine) -> Service:
    return Service(
        store=store,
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
def client(store: StoreStub, runner: Runner) -> rpc.TestClient:
    rpc_service = rpc.TestService()
    setup(
        rpc=rpc_service,
        runner=runner,
        on_flight_saved=store.on_flight_saved.add_listener,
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


@pytest.mark.asyncio
async def test_advance(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    await client.call("flight.advance")
    await client.call("flight.advance")
    await client.call("flight.advance")
    await client.call("flight.advance")
    flight = await client.call("flight.get", result_type=Flight)
    generated_output.save("after-advance-1", flight)


async def wait(client: rpc.TestClient, predicate: Callable[[Flight], bool]) -> Flight:
    timeout = Timeout(1)
    while True:
        flight = await client.call("flight.get", result_type=Flight)
        if predicate(flight):
            return flight
        timeout.check()


async def wait_done(client: rpc.TestClient) -> Flight:
    return await wait(client, lambda f: f.state == "done")


async def wait_paused(client: rpc.TestClient) -> Flight:
    return await wait(client, lambda f: f.runner_state == "paused")


def setup_align_error(machine: IMachine):
    pstub.method(machine.visual_align).return_value = Err(
        models.AlignError(
            message="example error",
        )
    )


def clear_align_error(machine: IMachine):
    pstub.method(machine.visual_align).return_value = Ok(
        models.AlignedPart(
            by=models.AlignedBy.MACHINE,
            nozzle="left",
            reference=Vec3.zero(),
            position=Vec3(1, 2, 0),
            rotation=Angle(degrees=0),
        )
    )


def save_events(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    events = unique_justseen(client.notifications.pluck(type=Flight))
    for n, event in enumerate(events):
        suffix = "-".join(
            (
                event.last_action.type if event.last_action else "none",
                event.next_action.action if event.next_action else "none",
            ),
        )
        generated_output.save(f"{generated_output.test_name}/{n:02}-{suffix}", event)


@pytest.mark.asyncio
async def test_autonomous_all_ok(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    await client.call("flight.resume")

    flight = await wait_done(client)

    assert flight.outcome == "completed"

    save_events(client, generated_output)


@pytest.mark.asyncio
async def test_autonomous_all_fail(machine: IMachine, client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    setup_align_error(machine)

    await client.call("flight.set_pause_on_fail", params=dict(enabled=False))
    await client.call("flight.resume")

    flight = await wait_done(client)

    assert flight.outcome == "partially_completed"

    save_events(client, generated_output)


@pytest.mark.asyncio
async def test_pause_on_fail(machine: IMachine, client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    setup_align_error(machine)

    await client.call("flight.set_pause_on_fail", params=dict(enabled=True))
    await client.call("flight.resume")

    flight = await wait_paused(client)

    assert flight.paused_on is not None

    generated_output.save("paused_on_fail", flight)


@pytest.mark.asyncio
async def test_skip_placement(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    await client.call("flight.skip_placement", params=dict(board_name="ring-light", placement_name="R1"))
    await client.call("flight.resume")

    flight = await wait_done(client)

    assert flight.outcome == "partially_completed"

    generated_output.save("skip_placement", flight)


@pytest.mark.asyncio
async def test_cancel_placement(machine: IMachine, client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    setup_align_error(machine)

    await client.call("flight.set_pause_on_fail", params=dict(enabled=True))
    await client.call("flight.resume")

    flight = await wait_paused(client)

    await client.call("flight.cancel_placement")

    clear_align_error(machine)

    await client.call("flight.resume")
    flight = await wait_done(client)

    generated_output.save("cancel_placement", flight)


@pytest.mark.asyncio
async def test_takeover_feed_ok(
    machine: IMachine,
    client: rpc.TestClient,
    generated_output: GeneratedOutputFixture,
):
    await client.call(
        "flight.add_pause_point",
        params=dict(pause_point=dict(board="ring-light", placement="R1", type="fed")),
    )
    await client.call("flight.resume")

    flight = await wait_paused(client)

    assert flight.current_placement == "R1"
    assert flight.current_placement_state == "fed"

    await client.call("flight.takeover_feed")
    flight = await client.call("flight.get", result_type=Flight)

    assert flight.current_placement_state == "operator_feed"

    generated_output.save("takeover_feed_ok", flight)


@pytest.mark.asyncio
async def test_takeover_feed_err(
    machine: IMachine,
    client: rpc.TestClient,
    generated_output: GeneratedOutputFixture,
):
    def feed(part: job.Part):
        print(part.name)
        if part.name == "R-0805-330R":
            return Err(feeders.FeederError("simulated feeder error"))
        return Ok(
            replace(
                feeders.FedPart(
                    feeder_type="photon",
                    feeder_name="photon:1",
                    part_name="stub",
                    pick_position=Vec3(1, 2, 3),
                ),
                part_name=part.name,
            )
        )

    pstub.method(machine.feed).side_effect = feed

    await client.call("flight.set_pause_on_fail", params=dict(enabled=True))
    await client.call("flight.resume")

    flight = await wait_paused(client)

    assert flight.current_placement == "R1"
    assert flight.current_placement_state == "feed_failed"

    await client.call("flight.takeover_feed")
    flight = await client.call("flight.get", result_type=Flight)

    assert flight.current_placement_state == "operator_feed"

    generated_output.save("takeover_feed_err", flight)
