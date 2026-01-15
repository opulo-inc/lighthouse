# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import threading

import pytest

from glimmer.common import protocol_stub as pstub
from glimmer.dogfood.common.lifespan import lifespan

from .machine import IMachine, create_machine_stub
from .repository import Repository
from .runner import Runner, State
from .service import AdvanceStatus, Service


@pytest.fixture
def machine() -> IMachine:
    return create_machine_stub()


@pytest.fixture
def repository(example_job) -> Repository:
    repository = Repository(job=example_job)
    repository.new()
    return repository


def test_basics(repository: Repository, machine: IMachine):
    service = Service(
        flight=repository,
        machine=machine,
    )
    runner = Runner(
        create_service=lambda: service,
    )

    emitted_results = []

    runner.on_advance.add_listener(lambda result: emitted_results.append(result))

    with lifespan(runner):
        assert runner.state == State.PAUSED
        runner.resume()

        while not service.flight.get().is_done:
            pass

    assert runner.state == State.STOPPED

    emitted_iter = iter(emitted_results)
    assert next(emitted_iter) == AdvanceStatus.STARTED_FLIGHT
    assert next(emitted_iter) == (AdvanceStatus.STARTED_BOARD, "ring-light")

    placement_names = ("D1", "R1", "U1")

    for placement_name in placement_names:
        assert next(emitted_iter) == (AdvanceStatus.STARTED_PLACEMENT, "ring-light", placement_name)
        assert next(emitted_iter) == (AdvanceStatus.FED_PLACEMENT, "ring-light", placement_name)
        assert next(emitted_iter) == (AdvanceStatus.PICKED_PLACEMENT, "ring-light", placement_name)
        assert next(emitted_iter) == (AdvanceStatus.ALIGNED_PLACEMENT, "ring-light", placement_name)
        assert next(emitted_iter) == (AdvanceStatus.PLACED_PLACEMENT, "ring-light", placement_name)
        assert next(emitted_iter) == (AdvanceStatus.COMPLETED_PLACEMENT, "ring-light", placement_name)

    assert next(emitted_iter) == (AdvanceStatus.COMPLETED_BOARD, "ring-light")
    assert next(emitted_iter) == AdvanceStatus.COMPLETED_FLIGHT


def test_pause_resume(repository: Repository, machine: IMachine):
    service = Service(
        flight=repository,
        machine=machine,
    )
    runner = Runner(
        create_service=lambda: service,
    )

    with lifespan(runner):
        assert runner.state == State.PAUSED

        runner.resume()
        assert runner.state == State.RUNNING

        runner.wait_paused()
        assert runner.state == State.PAUSED

        runner.resume()
        assert runner.state == State.RUNNING

    assert runner.state == State.STOPPED


def test_pause_from_main_during_operation(repository: Repository, machine: IMachine):
    service = Service(
        flight=repository,
        machine=machine,
    )
    runner = Runner(
        create_service=lambda: service,
    )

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

    with lifespan(runner):
        runner.resume()
        assert runner.state == State.RUNNING

        feed_entered.wait()

        runner.request_pause()
        assert runner.state == State.PAUSING

        feed_continue.set()

        runner.wait_paused()
        assert runner.state == State.PAUSED

    assert runner.state == State.STOPPED

    assert emitted_results[-1] == (AdvanceStatus.FED_PLACEMENT, "ring-light", "D1"), (
        "the last completed action should be feeding D1"
    )
    assert pstub.method(machine.pick).call_count == 0, (
        "picking should not have been called since we paused during feeding"
    )
