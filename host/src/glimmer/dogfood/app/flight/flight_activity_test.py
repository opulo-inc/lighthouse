# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Generator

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


@pytest.fixture
def scenario() -> Generator[ApplicationScenario]:
    scenario = ApplicationScenario()
    try:
        yield scenario
    finally:
        scenario.shutdown()


def test_startup_and_single_step(scenario: ApplicationScenario, flight: Flight):
    activity = scenario.launch(FlightActivity(flight=flight))

    assert activity.state().runner_state == "paused"

    activity.actions.step_once()

    assert activity.state().runner_state == "paused", "should still be paused after a single step"
    assert activity.state().current_board_name is not None
    assert activity.state().current_placement_name is not None


def test_launches_review_activity(scenario: ApplicationScenario, flight: Flight):
    flight_activity = scenario.launch(FlightActivity(flight=flight))

    flight_activity.actions.set_placement_pause_point(
        board_name="board",
        placement_name="one",
        phase="align",
        enabled=True,
    )

    flight_activity.actions.resume()

    for _ in range(10000):
        if flight_activity.state().runner_state == "paused":
            scenario.step_until_idle()
            break
    else:
        raise AssertionError()

    assert flight_activity.state().runner_paused_reason == "placement"

    review_activity = scenario.activity(ReviewAlignActivity)
    assert review_activity.state().placement is not None

    review_activity.actions.resume()

    assert scenario.state.current_activity == ActivityKey("/flight"), (
        "should have pop()ed the review activity off the stack"
    )
