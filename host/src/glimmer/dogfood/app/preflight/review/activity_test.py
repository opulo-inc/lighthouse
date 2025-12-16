# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.geometry import Vec2, Vec3
from glimmer.dogfood.app.job import Job
from glimmer.dogfood.framework import ApplicationScenario

from . import schema
from .activity import ReviewActivity
from .machine_service import IMachineService, create_machine_service_stub
from .service import ReviewService


@pytest.fixture
def machine() -> IMachineService:
    machine = create_machine_service_stub()
    pstub.method(machine.get_bottom_camera_position).return_value = Vec3(100, 200, 30)
    pstub.method(machine.get_bottom_camera_pixels_per_mm).return_value = 42
    pstub.method(machine.get_primary_nozzle_offset).return_value = Vec3(-10, 10, 0)
    pstub.method(machine.get_secondary_nozzle_offset).return_value = Vec3(10, 10, 0)
    pstub.method(machine.get_workplane_z).return_value = 24
    pstub.method(machine.get_visual_home_position).return_value = Vec2(100, 100)
    return machine


@pytest.fixture
def ready_job(job: Job) -> Job:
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


def test_basic_workflow(
    ready_job: Job,
    machine: IMachineService,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    service = ReviewService.create(job=ready_job, machine=machine)
    activity = scenario.launch(
        ReviewActivity(service=service),
        enable_recorder=True,
    )

    state = activity.state()
    assert state.state == "ready", "should be ready"
    assert state.current_item_key is None, "should not be viewing an item yet"
    assert state.current_view is None, "should not be viewing an item yet"

    activity.actions.view_item("visual_home", "head")
    state = activity.state()
    assert state.state == "viewing_item", "should now be viewing an item"
    assert state.current_item_key == "visual_home", "should be viewing the visual home fiducial"
    assert state.current_view == "head", "should be using the head"

    activity.actions.move_to_park()
    state = activity.state()
    assert state.state == "ready", "should go back to ready when parking"
    assert state.current_item_key is None, "should no longer have a current item"
    assert state.current_view is None, "should no longer have a current view"

    activity.actions.view_item("visual_home", ("nozzle", "left"))
    state = activity.state()
    assert state.state == "viewing_item"
    assert state.current_item_key == "visual_home"
    assert state.current_view == ("nozzle", "left")

    activity.actions.view_item("bottom_camera", "head")
    state = activity.state()
    assert state.state == "viewing_item"
    assert state.current_item_key == "bottom_camera"
    assert state.current_view == "head"

    activity.actions.view_item("bottom_camera", ("nozzle", "right"))
    state = activity.state()
    assert state.state == "viewing_item"
    assert state.current_item_key == "bottom_camera"
    assert state.current_view == ("nozzle", "right")

    activity.actions.view_item(("feeder", "photon:1"), "head")
    state = activity.state()
    assert state.state == "viewing_item"
    assert state.current_item_key == ("feeder", "photon:1")
    assert state.current_view == "head"

    activity.actions.view_item(("feeder", "photon:1"), ("nozzle", "left"))
    state = activity.state()
    assert state.state == "viewing_item"
    assert state.current_item_key == ("feeder", "photon:1")
    assert state.current_view == ("nozzle", "left")

    activity.actions.view_item(("fiducial", "ring-light", "FID1"), "head")
    state = activity.state()
    assert state.state == "viewing_item"
    assert state.current_item_key == ("fiducial", "ring-light", "FID1")
    assert state.current_view == "head"

    activity.actions.view_item(("fiducial", "ring-light", "FID1"), ("nozzle", "right"))
    state = activity.state()
    assert state.state == "viewing_item"
    assert state.current_item_key == ("fiducial", "ring-light", "FID1")
    assert state.current_view == ("nozzle", "right")

    activity.actions.view_item(("placement", "ring-light", "D1"), "head")
    state = activity.state()
    assert state.state == "viewing_item"
    assert state.current_item_key == ("placement", "ring-light", "D1")
    assert state.current_view == "head"

    activity.actions.view_item(("placement", "ring-light", "D1"), ("nozzle", "right"))
    state = activity.state()
    assert state.state == "viewing_item"
    assert state.current_item_key == ("placement", "ring-light", "D1")
    assert state.current_view == ("nozzle", "right")

    activity.actions.confirm()
    state = activity.state()
    assert state.state == "done"

    # Save example data
    def state_key(s: schema.Review):
        item = s.current_item_key
        view = s.current_view
        if not item or not view:
            return s.state
        item = "_".join(item) if isinstance(item, tuple) else item
        view = "_".join(view) if isinstance(view, tuple) else view
        return f"{s.state}_{item}_{view}"

    for state in activity.recorder().unique_timeline_of(state_key):
        scenario.encode_and_save(state, example_data_path / f"{state_key(state)}.json")


def test_cancel(
    ready_job: Job,
    machine: IMachineService,
    scenario: ApplicationScenario,
):
    service = ReviewService.create(job=ready_job, machine=machine)
    activity = scenario.launch(
        ReviewActivity(service=service),
        enable_recorder=True,
    )

    activity.actions.cancel()

    assert activity.state().was_cancelled is True
    assert scenario.state.current_activity is None
