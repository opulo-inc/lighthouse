# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading
import time
from unittest import mock

import pytest

from glimmer.threading.looping import LoopingThread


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
