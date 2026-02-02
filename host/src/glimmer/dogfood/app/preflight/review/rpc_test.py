# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable

import pytest

from glimmer.common.geometry import Vec3
from glimmer.dogfood.app import job
from glimmer.dogfood.app.conftest import GeneratedOutputFixture
from glimmer.dogfood.app.preflight.check import StoreStub
from glimmer.dogfood.common import rpc

from . import model
from .machine import IMachine, create_machine_stub
from .rpc import Check, setup
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def ready_job(example_job: job.Job) -> job.Job:
    for feeder in example_job.feeders.values():
        feeder.is_initialized = True
        feeder.is_confirmed = True
        feeder.pick_position = Vec3(42, 24, 5)
        assert feeder.is_ready_for_flight

    for board in example_job.boards.values():
        for fiducial in board.fiducials.values():
            fiducial.confirmed_position = fiducial.pose.world_position
            assert fiducial.is_ready_for_flight
        board.is_pose_confirmed = True
        assert board.is_ready_for_flight

    return example_job


@pytest.fixture
def store(ready_job: job.Job) -> StoreStub[model.Check]:
    return StoreStub(
        check_=model.Check(
            job=ready_job,
        )
    )


@pytest.fixture
def create_service(machine: IMachine, store: StoreStub[model.Check]) -> Callable[[], Service]:
    def factory():
        return Service(
            machine=machine,
            store=store,
        )

    return factory


@pytest.fixture
def client(store: StoreStub[model.Check], create_service: Callable[[], Service]) -> rpc.TestClient:
    rpc_service = rpc.TestService()
    setup(
        rpc=rpc_service,
        create_service=create_service,
        on_check_saved=store.on_saved.add_listener,
    )
    return rpc.TestClient(rpc_service)


@pytest.mark.asyncio
async def test_get(client: rpc.TestClient):
    check = await client.call("preflight.review.get", result_type=Check)
    assert check.state == "initial"


@pytest.mark.asyncio
async def test_basic_flow(client: rpc.TestClient, generated_output: GeneratedOutputFixture):
    check = await client.call("preflight.review.start", result_type=Check)

    assert check.state == "ready"
    assert check.current_key is None
    assert check.current_view is None
    generated_output.save("ready", check)

    check = await client.call(
        "preflight.review.view_item",
        dict(key=("visual_home", "head")),
        result_type=Check,
    )

    assert check.state == "viewing_item", "should now be viewing an item"
    assert check.current_key == ("visual_home", "head"), "should be viewing visual home from the head camera"

    check = await client.call("preflight.review.move_to_park", result_type=Check)

    assert check.state == "ready", "should be back to ready state"
    assert check.current_key is None
    assert check.current_view is None

    # Step through other views to generate example data
    all_views = (
        ("visual_home", "head"),
        ("visual_home", "left"),
        ("visual_home", "right"),
        ("bottom_camera", "head"),
        ("bottom_camera", "left"),
        ("bottom_camera", "right"),
        ("feeder", "photon:1", "head"),
        ("feeder", "photon:1", "left"),
        ("feeder", "photon:1", "right"),
        ("fiducial", "ring-light", "FID1", "head"),
        ("fiducial", "ring-light", "FID1", "left"),
        ("fiducial", "ring-light", "FID1", "right"),
        ("placement", "ring-light", "D1", "head"),
        ("placement", "ring-light", "D1", "left"),
        ("placement", "ring-light", "D1", "right"),
    )

    for key in all_views:
        check = await client.call(
            "preflight.review.view_item",
            dict(key=key),
            result_type=Check,
        )
        assert check.state == "viewing_item"
        assert check.current_key == key
        assert check.current_view == key[-1]
        generated_output.save(f"{check.state}-{'-'.join(key)}", check)

    await client.call("preflight.review.confirm")

    check = await client.call("preflight.review.get", result_type=Check)
    assert check.is_done is True
    assert check.state == "done"
    assert check.outcome == "completed"
    generated_output.save("done", check)
