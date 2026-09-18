# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import threading

import pytest

from glimmer.common import lifespan
from glimmer.common import protocol_stub as pstub
from glimmer.common.timeout import Timeout
from glimmer.dogfood.app import service_context

from .autopilot import Autopilot, AutopilotState
from .conftest import Helper
from .machine import IMachine
from .machine_stub import MachineStubber
from .model import LastActionType, PausePoint, PausePointType, PlacementOutcome, PlacementState
from .service import Service


@pytest.fixture
def autopilot(service: Service) -> Autopilot:
    return Autopilot(
        flight=service_context.create_passthrough(service),
        flight_ro=service_context.create_passthrough(service),
    )


def wait_state(autopilot: Autopilot, *states: AutopilotState):
    timeout = Timeout(1)
    while autopilot.state not in states:
        timeout.check()


def test_basics(autopilot: Autopilot, h: Helper):
    emitted_results = []

    autopilot.on_advanced.add_listener(emitted_results.append)

    with lifespan.enter(autopilot):
        assert autopilot.state == AutopilotState.PAUSED
        autopilot.resume()

        # Should pause itself once the flight is complete
        wait_state(autopilot, AutopilotState.PAUSED)

    assert autopilot.state == AutopilotState.STOPPED, "should be stopped after exiting lifespan"

    emitted_iter = iter(emitted_results)
    assert next(emitted_iter) == LastActionType.STARTED_FLIGHT
    assert next(emitted_iter) == (LastActionType.STARTED_BOARD, "ring-light")

    for placement_name in h.placement_names:
        assert next(emitted_iter) == (LastActionType.STARTED_PLACEMENT, "ring-light", placement_name)
        assert next(emitted_iter) == (LastActionType.FED, "ring-light", placement_name)
        assert next(emitted_iter) == (LastActionType.PICKED, "ring-light", placement_name)
        assert next(emitted_iter) == (LastActionType.ALIGNED, "ring-light", placement_name)
        assert next(emitted_iter) == (LastActionType.PLACED, "ring-light", placement_name)
        assert next(emitted_iter) == (LastActionType.FINISHED_PLACEMENT, "ring-light", placement_name)

    assert next(emitted_iter) == (LastActionType.FINISHED_BOARD, "ring-light")
    assert next(emitted_iter) == LastActionType.FINISHED_FLIGHT

    assert h.flight.state == "done", "flight should be done"


def test_pause_resume(autopilot: Autopilot):
    with lifespan.enter(autopilot):
        assert autopilot.state == AutopilotState.PAUSED

        autopilot.resume()
        assert autopilot.state == AutopilotState.RESUMING

        autopilot.pause(wait=1)
        assert autopilot.state == AutopilotState.PAUSED

        autopilot.resume()
        assert autopilot.state == AutopilotState.RESUMING

    assert autopilot.state == AutopilotState.STOPPED


def test_pause_from_main_during_operation(machine_stubber: MachineStubber, machine: IMachine, autopilot: Autopilot):
    emitted_results = []

    autopilot.on_advanced.add_listener(emitted_results.append)

    feed_entered = threading.Event()
    feed_continue = threading.Event()

    def feed_stub(*args, **kwargs):
        feed_entered.set()
        feed_continue.wait()
        return machine_stubber.feed_stub(*args, **kwargs)

    pstub.method(machine.feed).side_effect = feed_stub
    pstub.method(machine.pick).side_effect = RuntimeError("Should not be called")

    with lifespan.enter(autopilot):
        autopilot.resume()

        feed_entered.wait()

        autopilot.pause(wait=False)
        assert autopilot.state == AutopilotState.PAUSING

        feed_continue.set()

        autopilot.pause(wait=1)
        assert autopilot.state == AutopilotState.PAUSED

    assert autopilot.state == AutopilotState.STOPPED

    assert emitted_results[-1] == (LastActionType.FED, "ring-light", "D1"), (
        "the last completed action should be feeding D1"
    )
    assert pstub.method(machine.pick).call_count == 0, (
        "picking should not have been called since we paused during feeding"
    )


def test_pause_on_failure(autopilot: Autopilot, h: Helper):
    h.machine_stubber.err_on_feed = True

    with lifespan.enter(autopilot):
        autopilot.resume()

        wait_state(autopilot, AutopilotState.PAUSED)

        pp = autopilot.paused_on
        assert pp is not None
        assert pp.placement.board_name == "ring-light", "should have paused on the first board"
        assert pp.placement.name == "D1", "should have paused on the first placement"
        assert pp.placement.state == PlacementState.FEED_FAILED, "should have paused on feed failure"

        current = h.flight.current_placement
        assert current is not None, "should have a current placement"
        assert current.job.name == "D1", "should be paused on placement D1"
        assert current.state == PlacementState.FEED_FAILED, "placement D1 should be in FEED_FAILED state"

        autopilot.resume()

        wait_state(autopilot, AutopilotState.PAUSED)

        pp = autopilot.paused_on
        assert pp is not None
        assert pp.placement.name == "R1", "should have paused on the second placement"
        assert pp.placement.state == PlacementState.FEED_FAILED, "should have paused on feed failure"

        assert h.d1.outcome == PlacementOutcome.FAILED, "should have cancelled D1, since it was resumed after failing"


def test_pause_on_placement(autopilot: Autopilot, h: Helper):
    with lifespan.enter(autopilot):
        h.service.add_pause_point(PausePoint(placement="R1", type=PausePointType.PICKED))
        autopilot.resume()

        wait_state(autopilot, AutopilotState.PAUSED)

        pp = autopilot.paused_on
        assert pp is not None
        assert pp.placement.name == "R1", "should have paused on placement R1"

        current = h.flight.current_placement
        assert current is not None, "should have a current placement"
        assert current.job.name == "R1", "should be paused on placement R1"
        assert current.state == PlacementState.PICKED, "placement R1 should be in PICKED state"

        autopilot.resume()
        wait_state(autopilot, AutopilotState.RUNNING, AutopilotState.PAUSED)

        assert autopilot.paused_on is None, "paused on should be cleared after resuming"
