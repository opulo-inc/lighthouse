# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import threading

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.common.result import Err
from glimmer.common.timeout import Timeout
from glimmer.dogfood.app import job
from glimmer.dogfood.app.feeders import FeederError
from glimmer.dogfood.common import lifespan

from .machine import IMachine, create_machine_stub
from .models import FailurePoint, Flight, LastActionType, PausePoint, PlacementOutcome, PlacementState
from .runner import Runner, State
from .service import Service
from .store import StoreStub


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def store(example_job: job.Job) -> StoreStub:
    store = StoreStub(
        job_=example_job,
        flight_=Flight(job=example_job),
    )
    return store


@pytest.fixture
def flight(store: StoreStub, machine: IMachine) -> Service:
    return Service(
        store=store,
        machine=machine,
    )


@pytest.fixture
def runner(flight: Service) -> Runner:
    return Runner(
        create_flight=lambda: flight,
    )


def wait_state(runner: Runner, *states: State):
    timeout = Timeout(1)
    while runner.state not in states:
        timeout.check()


def test_basics(runner: Runner):
    emitted_results = []

    runner.on_advance.add_listener(lambda result: emitted_results.append(result))

    with lifespan.enter(runner):
        assert runner.state == State.PAUSED
        runner.resume()

        # Should pause itself once the flight is complete
        wait_state(runner, State.PAUSED)

    assert runner.state == State.STOPPED, "should be stopped after exiting lifespan"

    emitted_iter = iter(emitted_results)
    assert next(emitted_iter) == LastActionType.STARTED_FLIGHT
    assert next(emitted_iter) == (LastActionType.STARTED_BOARD, "ring-light")

    placement_names = ("D1", "R1", "U1")

    for placement_name in placement_names:
        assert next(emitted_iter) == (LastActionType.STARTED_PLACEMENT, "ring-light", placement_name)
        assert next(emitted_iter) == (LastActionType.FED_PLACEMENT, "ring-light", placement_name)
        assert next(emitted_iter) == (LastActionType.PICKED_PLACEMENT, "ring-light", placement_name)
        assert next(emitted_iter) == (LastActionType.ALIGNED_PLACEMENT, "ring-light", placement_name)
        assert next(emitted_iter) == (LastActionType.PLACED_PLACEMENT, "ring-light", placement_name)
        assert next(emitted_iter) == (LastActionType.FINISHED_PLACEMENT, "ring-light", placement_name)

    assert next(emitted_iter) == (LastActionType.FINISHED_BOARD, "ring-light")
    assert next(emitted_iter) == LastActionType.FINISHED_FLIGHT

    assert runner.flight.get().state == "done", "flight should be done"


def test_pause_resume(runner: Runner):
    with lifespan.enter(runner):
        assert runner.state == State.PAUSED

        runner.resume()
        assert runner.state == State.RESUMING

        runner.pause(wait=1)
        assert runner.state == State.PAUSED

        runner.resume()
        assert runner.state == State.RESUMING

    assert runner.state == State.STOPPED


def test_pause_from_main_during_operation(runner: Runner, machine: IMachine):
    emitted_results = []

    runner.on_advance.add_listener(lambda result: emitted_results.append(result))

    feed_result = pstub.method(machine.feed).return_value
    feed_entered = threading.Event()
    feed_continue = threading.Event()

    def feed_stub(*args, **kwargs):
        feed_entered.set()
        feed_continue.wait()
        return feed_result

    pstub.method(machine.feed).side_effect = feed_stub
    pstub.method(machine.pick).side_effect = RuntimeError("Should not be called")

    with lifespan.enter(runner):
        runner.resume()

        feed_entered.wait()

        runner.pause(wait=False)
        assert runner.state == State.PAUSING

        feed_continue.set()

        runner.pause(wait=1)
        assert runner.state == State.PAUSED

    assert runner.state == State.STOPPED

    assert emitted_results[-1] == (LastActionType.FED_PLACEMENT, "ring-light", "D1"), (
        "the last completed action should be feeding D1"
    )
    assert pstub.method(machine.pick).call_count == 0, (
        "picking should not have been called since we paused during feeding"
    )


def test_pause_on_failure(runner: Runner, machine: IMachine):
    pstub.method(machine.feed).return_value = Err(FeederError("test failure"))

    with lifespan.enter(runner):
        runner.resume()

        wait_state(runner, State.PAUSED)

        pp = runner.pause_point
        assert isinstance(pp, FailurePoint)
        assert pp.board == "ring-light", "should have paused on the first board"
        assert pp.placement == "D1", "should have paused on the first placement"
        assert pp.state == PlacementState.FEED_FAILED, "should have paused on feed failure"

        current = runner.flight.get().current_placement
        assert current is not None, "should have a current placement"
        assert current.job.name == "D1", "should be paused on placement D1"
        assert current.state == PlacementState.FEED_FAILED, "placement D1 should be in FEED_FAILED state"

        runner.resume()

        wait_state(runner, State.PAUSED)

        pp = runner.pause_point
        assert isinstance(pp, FailurePoint)

        assert pp.board == "ring-light", "should have paused on the first board"
        assert pp.placement == "R1", "should have paused on the second placement"
        assert pp.state == PlacementState.FEED_FAILED, "should have paused on feed failure"

        first_placement = runner.flight.get().boards["ring-light"].placements["D1"]
        assert first_placement.outcome == PlacementOutcome.FAILED, (
            "should have cancelled D1, since it was resumed after failing"
        )


def test_pause_on_placement(runner: Runner):
    with lifespan.enter(runner):
        runner.pause_points.add(placement="R1", state=PlacementState.PICKED)
        runner.resume()

        wait_state(runner, State.PAUSED)

        pp = runner.pause_point
        assert isinstance(pp, PausePoint)
        assert pp.placement == "R1", "should have paused on placement R1"

        current = runner.flight.get().current_placement
        assert current is not None, "should have a current placement"
        assert current.job.name == "R1", "should be paused on placement R1"
        assert current.state == PlacementState.PICKED, "placement R1 should be in PICKED state"

        runner.resume()
        wait_state(runner, State.RUNNING, State.PAUSED)

        assert runner.pause_point is None, "pause point should be cleared after resuming"
