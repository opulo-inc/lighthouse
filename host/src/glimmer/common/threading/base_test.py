# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading
import time
from unittest import mock

import pytest

from .base import BaseThread
from .promise import CancelledError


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


@pytest.mark.asyncio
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


def test_stop_from_within_thread():
    started = threading.Event()
    threads = []

    def task():
        started.set()
        threads[0].stop()

    t = BaseThread(task)
    threads.append(t)
    t.start()

    assert started.wait()

    with pytest.raises(CancelledError):
        assert t.result()


def test_repr():
    started = threading.Event()
    should_stop = threading.Event()

    def task():
        started.set()
        _ = should_stop.wait()

    t = BaseThread(task)

    # Will look like <BaseThread None name=test_repr.<locals>.task id=None daemon=False status=not started promise=<Promise #102a40be0 state=PENDING value=None>>
    rep = f"{t!r}"
    assert rep.startswith("<BaseThread")
    assert "status=not started" in rep

    t.start()
    assert started.wait()

    rep = f"{t!r}"
    assert "status=running" in rep

    should_stop.set()
    t.stop()

    rep = f"{t!r}"
    assert "status=stopped" in rep
