# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import pytest

from glimmer.dogfood.framework import ActivityKey, ApplicationScenario

from .flight import Flight
from .flight_activity import FlightActivity
from .flight_test import BOARD
from .provider_stub import ProviderStub
from .repository import Repository
from .review_align_activity import ReviewAlignActivity


@pytest.fixture
def flight() -> Flight:
    repository = Repository(boards={BOARD.name: BOARD})
    provider = ProviderStub()
    flight = Flight.create(provider=provider, repository=repository)
    return flight


def test_basic(flight):
    scenario = ApplicationScenario()
    activity = scenario.launch(FlightActivity(flight=flight))

    assert activity.state.sequencer_state == "not_started"

    activity.step()

    assert activity.state.sequencer_state == "running"
    assert activity.state.current_board_name is not None
    assert activity.state.current_placement_name is not None


def test_launches_review_activity(flight):
    scenario = ApplicationScenario()
    flight_activity = scenario.launch(FlightActivity(flight=flight))

    flight_activity.set_placement_pause_point(board_name="board", placement_name="one", phase="align", enabled=True)

    while flight_activity.state.sequencer_state != "paused":
        flight_activity.step()

    review_activity = scenario.activity(ReviewAlignActivity)
    assert review_activity.state.placement is not None

    review_activity.resume()

    assert scenario.state.current_activity == ActivityKey("/flight"), (
        "should have pop() the review activity off the stack"
    )
