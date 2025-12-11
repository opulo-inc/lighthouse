# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.dogfood.app.job import Job
from glimmer.dogfood.framework import ApplicationScenario

from . import schema
from .activity import ReviewActivity
from .machine_service import MachineServiceStub
from .model import Review
from .service import ReviewService


@pytest.fixture
def machine() -> MachineServiceStub:
    return MachineServiceStub()


@pytest.fixture
def ready_job(job: Job) -> Job:
    for feeder in job.feeders.values():
        feeder.is_initialized = True
        feeder.is_confirmed = True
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
    machine: MachineServiceStub,
    scenario: ApplicationScenario,
    example_data_path: Path,
):
    review = Review(job=ready_job)
    service = ReviewService(review=review, machine=machine)

    activity = scenario.launch(
        ReviewActivity(service=service),
        enable_recorder=True,
    )

    state = activity.state()
    assert state.state == "ready", "should be ready"
    assert state.current_item is None, "should not be viewing an item yet"
    assert state.current_view is None, "should not be viewing an item yet"

    activity.actions.move_head_to_reference()
    state = activity.state()
    assert state.state == "viewing_item", "should now be viewing an item"
    assert state.current_item == "reference", "should be viewing the reference"
    assert state.current_view == "head", "should be using the head"

    activity.actions.move_to_park()
    state = activity.state()
    assert state.state == "ready", "should go back to ready when parking"
    assert state.current_item is None, "should no longer have a current item"
    assert state.current_view is None, "should no longer have a current view"

    activity.actions.move_nozzle_to_reference("left")
    state = activity.state()
    assert state.state == "viewing_item"
    assert state.current_item == "reference"
    assert state.current_view == ("nozzle", "left")

    activity.actions.move_head_to_feeder("photon:1")
    state = activity.state()
    assert state.state == "viewing_item"
    assert state.current_item == ("feeder", "photon:1")
    assert state.current_view == "head"

    activity.actions.move_nozzle_to_feeder("photon:1")
    state = activity.state()
    assert state.state == "viewing_item"
    assert state.current_item == ("feeder", "photon:1")
    assert state.current_view == ("nozzle", "left")

    activity.actions.move_head_to_fiducial("ring-light", "FID1")
    state = activity.state()
    assert state.state == "viewing_item"
    assert state.current_item == ("fiducial", "ring-light", "FID1")
    assert state.current_view == "head"

    activity.actions.move_nozzle_to_fiducial("right", "ring-light", "FID1")
    state = activity.state()
    assert state.state == "viewing_item"
    assert state.current_item == ("fiducial", "ring-light", "FID1")
    assert state.current_view == ("nozzle", "right")

    activity.actions.move_head_to_placement("ring-light", "D1")
    state = activity.state()
    assert state.state == "viewing_item"
    assert state.current_item == ("placement", "ring-light", "D1")
    assert state.current_view == "head"

    activity.actions.move_nozzle_to_placement("right", "ring-light", "D1")
    state = activity.state()
    assert state.state == "viewing_item"
    assert state.current_item == ("placement", "ring-light", "D1")
    assert state.current_view == ("nozzle", "right")

    # Save example data
    def state_key(s: schema.Review):
        item = s.current_item
        view = s.current_view
        if not item or not view:
            return s.state
        item = "_".join(item) if isinstance(item, tuple) else item
        view = "_".join(view) if isinstance(view, tuple) else view
        return f"{s.state}_{item}_{view}"

    for state in activity.recorder().unique_timeline_of(state_key):
        scenario.encode_and_save(state, example_data_path / f"{state_key(state)}.json")
