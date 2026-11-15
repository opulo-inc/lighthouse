# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator

import pytest
import pytest_asyncio

from glimmer.dogfood.app import feeders, job, settings
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.common import rpc

from .machine import IMachine, create_machine_stub
from .rpc import Controller, Flow
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def ready_job(example_job: job.Job) -> job.Job:
    # TODO: Ready feeders?
    # for feeder in example_job.feeders.values():
    #     if not isinstance(feeder, job.PhotonFeeder):
    #         continue
    #     feeder.is_initialized = True
    #     feeder.is_confirmed = True
    #     feeder.position = Vec3(42, 24, 5)
    #     assert feeder.is_ready_for_flight

    for board in example_job.boards.values():
        for fiducial in board.fiducials.values():
            fiducial.confirmed_position = fiducial.pose.world_position
            assert fiducial.is_ready_for_flight
        board.is_pose_confirmed = True
        assert board.is_ready_for_flight

    return example_job


@pytest_asyncio.fixture
async def client(
    machine: IMachine,
    settings_service: settings.Service,
    feeders_service: feeders.Service,
    job_service: job.Service,
    ready_job: job.Job,
) -> AsyncGenerator[rpc.TestClient]:
    service = Service(
        feeders=feeders_service,
        machine=machine,
        settings=settings_service,
        job=job_service,
    )
    service.reset()

    rpcsvc = rpc.ServiceStub()
    rpcsvc.register(Controller(rpcsvc=rpcsvc, svc=service))

    async with rpc.create_test_client(rpcsvc) as client:
        yield client


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    flow = await client.call("preflight.review.get", result_type=Flow)
    assert flow.state == "initial"


@pytest.mark.asyncio
async def test_basic_flow(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    flow = await client.call("preflight.review.start", result_type=Flow)

    assert flow.state == "ready"
    assert flow.item is None
    assert flow.view is None
    generated_output.save("ready", flow)

    flow = await client.call(
        "preflight.review.view_item",
        dict(item="visual_home", view="head"),
        result_type=Flow,
    )

    assert flow.state == "viewing_item"
    assert flow.item == "visual_home"
    assert flow.view == "head"

    flow = await client.call("preflight.review.stop_viewing", result_type=Flow)

    assert flow.state == "ready", "should be back to ready state after stopping viewing"
    assert flow.item is None
    assert flow.view is None

    # Step through other views to generate example data
    all_views = (
        ("visual_home", "head"),
        ("visual_home", "left"),
        ("visual_home", "right"),
        ("bottom_camera", "head"),
        ("bottom_camera", "left"),
        ("bottom_camera", "right"),
        (("feeder", "photon:1"), "head"),
        (("feeder", "photon:1"), "left"),
        (("feeder", "photon:1"), "right"),
        (("fiducial", "ring-light", "FID1"), "head"),
        (("fiducial", "ring-light", "FID1"), "left"),
        (("fiducial", "ring-light", "FID1"), "right"),
        (("placement", "ring-light", "D1"), "head"),
        (("placement", "ring-light", "D1"), "left"),
        (("placement", "ring-light", "D1"), "right"),
    )

    for item, view in all_views:
        flow = await client.call(
            "preflight.review.view_item",
            dict(item=item, view=view),
            result_type=Flow,
        )
        assert flow.state == "viewing_item"
        assert flow.item == item
        assert flow.view == view

        item_name = "-".join(item) if isinstance(item, tuple) else item
        generated_output.save(f"{flow.state}-{item_name}-{view}", flow)

    await client.call("preflight.review.confirm")

    flow = await client.call("preflight.review.get", result_type=Flow)
    assert flow.state == "done"
    assert flow.outcome == "completed"
    generated_output.save("done", flow)
