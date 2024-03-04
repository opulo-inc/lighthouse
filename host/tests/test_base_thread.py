# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading
import time
from unittest import mock

import pytest

from glimmer.threading.base import BaseThread


def test_basic():
    def task(arg):
        return arg

    t = BaseThread(task, (42,))
    t.start()

    assert t.result() == 42

    t.stop()
    assert not t.is_alive


def test_basic_exception():
    class CustomError(Exception):
        pass

    def task():
        raise CustomError()

    t = BaseThread(task)
    t.start()

    with pytest.raises(CustomError):
        t.result()

    t.stop()
    assert not t.is_alive


def test_contextmgr():
    def task(arg):
        return arg

    t = BaseThread(task, (42,))

    with t:
        time.sleep(0)

    assert not t.is_alive
    assert t.result() == 42


@pytest.mark.asyncio()
async def test_await():
    def task(arg):
        return arg

    t = BaseThread(task, (42,))
    t.start()

    assert await t.promise == 42


def test_cancel_before_start():
    task = mock.Mock()
    t = BaseThread(task)

    assert t.promise.cancel()
    t.start()
    t.stop()

    assert not t.is_alive
    assert not task.called


def test_stop_timeout():
    started = threading.Event()
    should_stop = threading.Event()

    def task():
        started.set()
        _ = should_stop.wait()

    t = BaseThread(task)
    t.start()

    assert started.wait()
    assert t.is_alive

    with pytest.raises(TimeoutError):
        t.stop(timeout=0)

    should_stop.set()
