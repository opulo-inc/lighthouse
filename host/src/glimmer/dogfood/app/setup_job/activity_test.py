# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from pathlib import Path

import pytest

from glimmer.common import resources
from glimmer.dogfood.app.job import RepositoryStub, TOMLRepository
from glimmer.dogfood.framework import ApplicationScenario
from glimmer.dogfood.framework.state_recorder import StateRecorder

from .activity import SetupJobActivity


@pytest.fixture
def repository():
    return RepositoryStub.create(
        TOMLRepository.create_and_load(
            resources.path("configs/ring-light-two/job.toml"),
        )
    )


def test_basics(repository: RepositoryStub, example_data_path: Path):
    scenario = ApplicationScenario()
    activity = scenario.launch(SetupJobActivity(repository=repository))

    activity.save_encoded_state(example_data_path / "example.json")

    state = activity.state()

    assert len(state.parts) == 3
    assert len(state.feeders) == 3
    assert len(state.boards) == 1
    assert len(state.boards[0].fiducials) == 3
    assert len(state.boards[0].placements) == 3


def test_set_enabled(repository: RepositoryStub):
    scenario = ApplicationScenario()
    activity = SetupJobActivity(repository=repository)
    rec = StateRecorder(activity)

    activity = scenario.launch(activity)

    rec.reset()

    activity.actions.set_board_enabled(board_name="ring-light", enabled=False)

    assert len(rec.history) == 1, "should have notified listeners"
    assert rec.latest.boards[0].is_enabled is False
    assert repository.save_count_ == 1

    rec.reset()
    activity.actions.set_board_enabled(board_name="ring-light", enabled=True)
    assert rec.latest.boards[0].is_enabled is True
    assert repository.save_count_ == 2

    rec.reset()
    activity.actions.set_feeder_enabled(feeder_name="photon:1", enabled=False)

    assert len(rec.history) == 1, "should have notified listeners"
    assert rec.latest.feeders[0].is_enabled is False
    assert repository.save_count_ == 3

    rec.reset()
    activity.actions.set_fiducial_enabled(board_name="ring-light", fiducial_name="FID1", enabled=False)

    assert len(rec.history) == 1, "should have notified listeners"
    assert rec.latest.feeders[0].is_enabled is False
    assert repository.save_count_ == 4
