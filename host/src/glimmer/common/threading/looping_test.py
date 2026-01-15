# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading
import time

from .looping import LoopingThread


def test_basic():
    counter = [0]
    cont_loop = threading.Event()
    loop_itered = threading.Event()

    def task():
        _ = cont_loop.wait()

        counter[0] += 1

        loop_itered.set()

    t = LoopingThread(task)
    t.start()

    assert counter[0] == 0

    cont_loop.set()
    cont_loop.clear()
    assert loop_itered.wait(timeout=1)
    loop_itered.clear()
    assert counter[0] == 1

    cont_loop.set()
    cont_loop.clear()
    assert loop_itered.wait(timeout=1)
    loop_itered.clear()
    assert counter[0] == 2

    cont_loop.set()
    t.stop()

    # Stopping should cancel the promise and end the loop
    cont_loop.set()
    t.stop()

    assert counter[0] == 3  # One more iteration would've happened
    assert t.promise.cancelled
    assert not t.is_alive


def test_pause():
    loop_itered = threading.Event()
    counter = [0]

    def task():
        counter[0] += 1
        loop_itered.set()

    t = LoopingThread(task)
    t.start()

    _ = loop_itered.wait(timeout=0.1)
    loop_itered.clear()
    assert counter[0] > 0

    t.pause()
    _ = loop_itered.wait(timeout=0.1)
    loop_itered.clear()
    val_1 = counter[0]

    # Thread should already be paused
    assert t.wait_paused(timeout=0)

    # Thread should not loop while paused, so the counter should stay the same.
    time.sleep(0)
    assert counter[0] == val_1

    # Resuming the thread should allow it to continue and increase the counter.
    loop_itered.clear()
    t.resume()
    _ = loop_itered.wait(timeout=0.1)

    assert counter[0] > val_1
    t.stop()
