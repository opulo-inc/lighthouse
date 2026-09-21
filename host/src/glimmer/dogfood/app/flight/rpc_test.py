# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator, Callable, Generator

import pytest
import pytest_asyncio

from glimmer.common import lifespan
from glimmer.common.itertools_ext import unique_justseen
from glimmer.common.result import is_err
from glimmer.common.timeout import Timeout
from glimmer.dogfood.app import service_context
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import rpc

from .autopilot import Autopilot
from .conftest import Helper
from .rpc import Controller, Flight, Placement
from .service import Service

# NOTE: Most of these tests are simplified versions of those in autopilot_test.py and service_test.py. They mostly serve
# to exercise the RPC layer and generate usable example data for the client.


@pytest.fixture(autouse=True)
def setup_time_stub(time_stub):
    time_stub.reset_to_zero()


@pytest.fixture
def autopilot(service: Service) -> Generator[Autopilot]:
    autopilot = Autopilot(flight=service)

    with lifespan.enter(autopilot):
        yield autopilot


@pytest_asyncio.fixture
async def client(service: Service, autopilot: Autopilot) -> AsyncGenerator[rpc.TestClient]:
    controller = Controller(
        ctx=service_context.create_passthrough(service),
        ro_ctx=service_context.create_passthrough(service),
        ap_ctx=service_context.create_passthrough(autopilot),
        ro_ap_ctx=service_context.create_passthrough(autopilot),
    )

    async with rpc.create_test_client(controller) as client:
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    flight = await client.call("flight.get", result_type=Flight)
    assert flight.state == "not_started"
    assert flight.last_action is None
    assert flight.next_action is not None
    assert flight.next_action.type == "start_flight"

    generated_output.save(flight)


@pytest.mark.asyncio
async def test_advance(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    await client.call("flight.advance")
    await client.call("flight.advance")
    await client.call("flight.advance")
    await client.call("flight.advance")

    flight = await client.call("flight.get", result_type=Flight)

    generated_output.save(flight)


async def wait(client: rpc.TestClient, predicate: Callable[[Flight], bool]) -> Flight:
    timeout = Timeout(1)
    while True:
        flight = await client.call("flight.get", result_type=Flight)
        if predicate(flight):
            return flight
        timeout.check()


async def wait_done(client: rpc.TestClient) -> Flight:
    return await wait(client, lambda f: f.state == "done" and f.autopilot_state == "paused")


async def wait_paused(client: rpc.TestClient) -> Flight:
    return await wait(client, lambda f: f.autopilot_state == "paused")


def save_events(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    events = unique_justseen(client.notifications.of_type(type=Flight))
    for event in events:
        suffix = "-".join(
            (
                event.last_action.type if event.last_action else "none",
                event.next_action.type if event.next_action else "none",
            ),
        )
        generated_output.save_numbered(suffix, event)


@pytest.mark.asyncio
async def test_autonomous_all_ok(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    await client.call("flight.resume")

    flight = await wait_done(client)

    assert flight.outcome == "completed"

    save_events(client, generated_output)


@pytest.mark.asyncio
async def test_autonomous_all_fail(h: Helper, client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    h.machine_stubber.err_on_align = True

    await client.call("flight.set_pause_on_fail", params=dict(enabled=False))
    await client.call("flight.resume")

    flight = await wait_done(client)

    assert flight.outcome == "partially_completed"

    save_events(client, generated_output)


@pytest.mark.asyncio
async def test_pause_on_fail(h: Helper, client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    h.machine_stubber.err_on_align = True

    await client.call("flight.set_pause_on_fail", params=dict(enabled=True))
    await client.call("flight.resume")

    flight = await wait_paused(client)

    assert flight.paused_on is not None

    generated_output.save(flight)


@pytest.mark.asyncio
async def test_skip_placement(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    await client.call("flight.skip_placement", params=dict(board_name="ring-light", placement_name="R1"))
    await client.call("flight.resume")

    flight = await wait_done(client)

    assert flight.outcome == "partially_completed"

    generated_output.save(flight)


@pytest.mark.asyncio
async def test_cancel_placement(h: Helper, client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    h.machine_stubber.err_on_align = True

    await client.call("flight.set_pause_on_fail", params=dict(enabled=True))
    await client.call("flight.resume")

    flight = await wait_paused(client)

    await client.call("flight.cancel_placement")

    h.machine_stubber.err_on_align = False

    await client.call("flight.resume")
    flight = await wait_done(client)

    generated_output.save(flight)


@pytest.mark.asyncio
async def test_takeover_feed_ok(
    client: rpc.TestClient,
    generated_output: GeneratedOutputFixture,
):
    await client.call(
        "flight.add_pause_point",
        params=dict(pause_point=dict(board="ring-light", placement="R1", type="fed")),
    )
    await client.call("flight.resume")

    flight = await wait_paused(client)

    assert flight.current_placement is not None
    assert flight.current_placement.name == "R1"
    assert flight.current_placement.state == "fed"

    await client.call("flight.takeover_feed")
    flight = await client.call("flight.get", result_type=Flight)

    assert flight.current_placement is not None
    assert flight.current_placement.state == "fed"
    assert flight.current_placement.takeover_state == "feed"
    assert flight.current_placement.takeover_reason == "feed"

    generated_output.save(flight)


@pytest.mark.asyncio
async def test_takeover_feed_err(
    h: Helper,
    client: rpc.TestClient,
    generated_output: GeneratedOutputFixture,
):
    h.err_on_r1_feed = True

    await client.call("flight.set_pause_on_fail", params=dict(enabled=True))
    await client.call("flight.resume")

    flight = await wait_paused(client)

    assert flight.current_placement is not None
    assert flight.current_placement.name == "R1"
    assert flight.current_placement.state == "feed_failed"

    await client.call("flight.takeover_feed")
    flight = await client.call("flight.get", result_type=Flight)

    assert flight.current_placement is not None
    assert flight.current_placement.state == "feed_failed"
    assert flight.current_placement.takeover_state == "feed"
    assert flight.current_placement.takeover_reason == "feed"

    generated_output.save(flight)


@pytest.mark.asyncio
async def test_takeover_pick_ok(
    h: Helper,
    client: rpc.TestClient,
    generated_output: GeneratedOutputFixture,
):
    await client.call(
        "flight.add_pause_point",
        params=dict(pause_point=dict(board="ring-light", placement="R1", type="picked")),
    )
    await client.call("flight.resume")

    flight = await wait_paused(client)

    assert flight.current_placement is not None
    assert flight.current_placement.name == "R1"
    assert flight.current_placement.state == "picked"

    await client.call("flight.takeover_pick")
    flight = await client.call("flight.get", result_type=Flight)

    assert flight.current_placement is not None
    assert flight.current_placement.state == "picked"
    assert flight.current_placement.takeover_state == "pick"
    assert flight.current_placement.takeover_reason == "pick"

    generated_output.save(flight)


@pytest.mark.asyncio
async def test_takeover_pick_err(
    h: Helper,
    client: rpc.TestClient,
    generated_output: GeneratedOutputFixture,
):
    h.err_on_r1_pick = True

    await client.call("flight.set_pause_on_fail", params=dict(enabled=True))
    await client.call("flight.resume")

    flight = await wait_paused(client)

    assert flight.current_placement is not None
    assert flight.current_placement.name == "R1"
    assert flight.current_placement.state == "pick_failed"

    await client.call("flight.takeover_pick")
    flight = await client.call("flight.get", result_type=Flight)

    assert flight.current_placement is not None
    assert flight.current_placement.state == "pick_failed"
    assert flight.current_placement.takeover_state == "pick"
    assert flight.current_placement.takeover_reason == "pick"

    generated_output.save(flight)


@pytest.mark.asyncio
async def test_takeover_align_ok(
    client: rpc.TestClient,
    generated_output: GeneratedOutputFixture,
):
    await client.call(
        "flight.add_pause_point",
        params=dict(
            pause_point=dict(
                board="ring-light",
                placement="R1",
                type="aligned",
            )
        ),
    )
    await client.call("flight.resume")

    flight = await wait_paused(client)

    assert flight.current_placement is not None
    assert flight.current_placement.name == "R1"
    assert flight.current_placement.state == "aligned"

    await client.call("flight.takeover_align", result_type=Placement)

    flight = await client.call("flight.get", result_type=Flight)

    assert flight.current_placement is not None
    assert flight.current_placement.state == "aligned"
    assert flight.current_placement.takeover_state == "align"
    assert flight.current_placement.takeover_reason == "align"

    generated_output.save("aligned", flight)

    placement = await client.call(
        "flight.adjust_part_pose", params=dict(offset=[1, -1], rotation=7), result_type=Placement
    )
    assert placement.part_pose is not None
    assert placement.part_pose.offset_from_reference == (1, -1, 0)
    assert placement.part_pose.nozzle_rotation.degrees == 7

    flight = await client.call("flight.get", result_type=Flight)
    generated_output.save("adjusted", flight)


@pytest.mark.asyncio
async def test_takeover_align_err(
    h: Helper,
    client: rpc.TestClient,
    generated_output: GeneratedOutputFixture,
):
    h.err_on_r1_align = True

    await client.call("flight.set_pause_on_fail", params=dict(enabled=True))
    await client.call("flight.resume")

    flight = await wait_paused(client)

    assert flight.current_placement is not None
    assert flight.current_placement.name == "R1"
    assert flight.current_placement.state == "align_failed"

    await client.call("flight.takeover_align")
    flight = await client.call("flight.get", result_type=Flight)

    assert flight.current_placement is not None
    assert flight.current_placement.state == "align_failed"
    assert flight.current_placement.takeover_state == "align"
    assert flight.current_placement.takeover_reason == "align"

    generated_output.save(flight)

    await client.call("flight.confirm_aligned")
    flight = await client.call("flight.get", result_type=Flight)

    assert flight.current_placement is not None
    assert flight.current_placement.state == "aligned"
    assert flight.current_placement.aligned_part is not None
    assert flight.current_placement.aligned_part.by == "operator"
    assert is_err(flight.current_placement.machine_align_result)

    generated_output.save(flight)


@pytest.mark.asyncio
async def test_takeover_align_and_retry_feed(
    h: Helper, client: rpc.TestClient, generated_output: GeneratedOutputFixture
):
    # This tests a more complex flow where the user takes over an align failure, then retries the feed and follows
    # through to placement completion. This ensures that the takeover state is correctly maintained across multiple
    # actions, and generates sequential data showing the full takeover flow for the client tests/examples.

    h.err_on_r1_align = True

    await client.call("flight.set_pause_on_fail", params=dict(enabled=True))
    await client.call("flight.resume")

    flight = await wait_paused(client)

    assert flight.current_placement is not None
    assert flight.current_placement.name == "R1"
    assert flight.current_placement.state == "align_failed"

    # Clear unused notifications to make the generated output cleaner.
    client.notifications.all[:] = client.notifications.all[-2:0]

    h.err_on_r1_align = False

    await client.call("flight.takeover_align")
    await client.call("flight.retry_feed")
    await client.call("flight.confirm_fed")
    await client.call("flight.confirm_picked")
    await client.call("flight.confirm_aligned")

    save_events(client, generated_output)
