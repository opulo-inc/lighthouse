# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import math
import threading

from .looping import LoopingThread


def test_basic():
    count = 0
    max_count = 0
    cond = threading.Condition()

    def loop():
        nonlocal count
        nonlocal max_count

        with cond:
            assert cond.wait_for(lambda: count < max_count, timeout=1)
            count += 1
            cond.notify()

    t = LoopingThread(loop)

    with t:
        assert count == 0, "should not run yet since max_count is 0"

        with cond:
            # Wait for the first iteration
            max_count = 1
            cond.notify()
            assert cond.wait_for(lambda: count == 1, timeout=1)

            # Wait for the second iteration
            max_count = 2
            cond.notify()
            assert cond.wait_for(lambda: count == 2, timeout=1)

            # Allow exit
            max_count = math.inf
            cond.notify()

    assert count >= 3, "should have iterated at least once more before exiting"
    assert t.promise.cancelled
    assert not t.is_alive
