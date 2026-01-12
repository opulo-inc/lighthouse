# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable
from typing import cast

import pytest

from glimmer.common.geometry.vec3 import Vec3
from glimmer.dogfood2.app import job
from glimmer.dogfood2.app.preflight.check_repository import CheckRepositoryStub

from . import model
from .machine import IMachine, create_machine_stub
from .rpc import Check, ReviewRPC
from .service import Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def ready_job(example_job_repository: job.RepositoryStub) -> job.Job:
    job = example_job_repository.get()

    for feeder in job.feeders.values():
        feeder.is_initialized = True
        feeder.is_confirmed = True
        feeder.pick_position = Vec3(42, 24, 5)
        assert feeder.is_ready_for_flight

    for board in job.boards.values():
        for fiducial in board.fiducials.values():
            fiducial.confirmed_position = fiducial.pose.world_position
            fiducial.is_position_confirmed = True
            assert fiducial.is_ready_for_flight
        board.is_pose_confirmed = True
        assert board.is_ready_for_flight

    return job


@pytest.fixture
def repository(ready_job) -> CheckRepositoryStub:
    return CheckRepositoryStub(
        value=model.Check(
            job=ready_job,
        )
    )


@pytest.fixture
def create_service(machine: IMachine, repository: CheckRepositoryStub) -> Callable[[], Service]:
    def factory():
        return Service(
            machine=machine,
            repository=repository,
        )

    return factory


@pytest.fixture
def controller(create_service) -> ReviewRPC:
    return ReviewRPC(create_service=create_service)


def test_get(controller: ReviewRPC):
    response = controller.get()

    assert isinstance(response, Check)
    assert response.state == "initial"


def test_basic_flow(controller: ReviewRPC):
    controller.start()

    check = controller.get()
    assert check.state == "ready"
    assert check.current_key is None
    assert check.current_view is None

    controller.view_item(("visual_home", "head"))

    check = controller.get()
    assert check.state == "viewing_item", "should now be viewing an item"
    assert check.current_key == ("visual_home", "head"), "should be viewing visual home from the head camera"

    controller.move_to_park()

    check = controller.get()
    assert check.state == "ready", "should be back to ready state"
    assert check.current_key is None
    assert check.current_view is None

    # Step through other views to generate example data
    all_views = (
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
        controller.view_item(cast(model.ViewableItemKey, key))
        check = controller.get()
        assert check.state == "viewing_item"
        assert check.current_key == key
        assert check.current_view == key[-1]

    controller.confirm()

    check = controller.get()
    assert check.is_done is True
    assert check.state == "done"
    assert check.outcome == "completed"
