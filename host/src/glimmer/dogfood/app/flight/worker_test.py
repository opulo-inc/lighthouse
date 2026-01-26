# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import threading
from math import inf

import pytest

from glimmer.common import logging
from glimmer.common.timeout import Timeout
from glimmer.dogfood.common import lifespan

from .worker import State, Worker, WorkerError


def test_basic_lifespan():
    def loop():
        pass

    worker = Worker(loop=loop)

    with lifespan.enter(worker):
        assert worker.state == State.PAUSED, "worker should start paused"

    assert worker.state == State.STOPPED, "worker should be stopped after lifespan"


def test_resume_pause():
    count = 0
    max_count = 0
    cond = threading.Condition()

    def loop():
        nonlocal count
        nonlocal max_count

        with cond:
            # Notify here so that the test knows we've started the loop, important for checking resume state.
            cond.notify()

            logging.debug("loop waiting...", count=count, max_count=max_count)

            can_continue = cond.wait_for(lambda: count < max_count, timeout=5)

            logging.debug("loop awake", can_continue=can_continue, count=count, max_count=max_count)

            assert can_continue

            count += 1
            cond.notify()

    worker = Worker(loop=loop)

    captured_events = []
    worker.on_state_changed.add_listener(lambda state: captured_events.append(state))

    with lifespan.enter(worker):
        assert count == 0, "no loops should have run until the first call to resume"

        worker.resume()

        max_count = 1

        with cond:
            # Wait for the loop to run at least once
            cond.notify()

            assert cond.wait_for(lambda: count >= 1, timeout=1)
            assert count == 1, "should have only incremented once at this point"

            assert captured_events == [
                State.STARTING,
                State.PAUSED,
                State.RESUMING,
                State.RUNNING,
            ]
            captured_events.clear()

            # Run several pause/resume cycles
            for _ in range(5):
                worker.pause()

                max_count += 1
                cond.notify()

                assert cond.wait_for(lambda: worker.state == State.PAUSED, timeout=0.1)
                assert count == max_count, "should have incremented once more to finish the loop before pausing"

                worker.resume()

                assert cond.wait_for(lambda: worker.state == State.RUNNING, timeout=0.1)
                assert worker.state == State.RUNNING

                max_count += 1
                cond.notify()

                assert cond.wait_for(lambda: count >= max_count, timeout=1)  # noqa: B023
                assert count == max_count, "should have incremented once more after resuming"

                assert captured_events == [
                    State.PAUSING,
                    State.PAUSED,
                    State.RESUMING,
                    State.RUNNING,
                ]
                captured_events.clear()

            # Once more to let the worker exit
            max_count = inf
            cond.notify()

    assert captured_events == [
        # NOTE: Stopping is not emitted when stopping via lifespan __exit__.
        State.STOPPED,
    ]


def test_error_in_loop():
    def loop():
        raise RuntimeError("Test error")

    worker = Worker(loop=loop)
    captured_events = []
    captured_errors = []
    worker.on_state_changed.add_listener(lambda state: captured_events.append(state))
    worker.on_error.add_listener(lambda err: captured_errors.append(err))

    with pytest.raises(ExceptionGroup) as err:  # noqa: PT012, SIM117
        with lifespan.enter(worker):
            worker.resume()

            t = Timeout(1)

            while not t.expired:
                if worker.error:
                    break
            else:
                pytest.fail("worker did not error as expected")

    assert isinstance(err.value.exceptions[0], WorkerError)

    assert worker.state == State.STOPPED

    assert isinstance(worker.error, RuntimeError)

    assert len(captured_errors) == 1
    assert isinstance(captured_errors[0], RuntimeError)

    assert captured_events == [
        State.STARTING,
        State.PAUSED,
        State.RESUMING,
        State.RUNNING,
        State.ERRORED,
        State.STOPPED,
    ]
