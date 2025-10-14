# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import threading
from functools import partial

import pytest

from .call_queue import CallQueue, QueuedCall


def test_queued_call_run():
    call = QueuedCall(fn=lambda: "bello")
    promise = call.run()

    assert not call.cancelled
    assert promise.settled
    assert promise.result() == "bello"


def test_queued_call_run_raises():
    def target():
        raise ValueError("oops")

    call = QueuedCall(fn=target)
    promise = call.run()

    assert not call.cancelled
    assert promise.settled

    with pytest.raises(ValueError, match="oops"):
        promise.result()


def test_queued_call_run_raises_special_exception():
    def target():
        raise KeyboardInterrupt("bello")

    call = QueuedCall(fn=target)
    promise = call.promise

    with pytest.raises(KeyboardInterrupt, match="bello"):
        call.run()

    assert promise.settled
    assert promise.rejected
    assert isinstance(promise.error, KeyboardInterrupt)


def test_queued_call_cancel_before_run():
    was_called = threading.Event()

    def target():
        was_called.set()
        return "bello"

    call = QueuedCall(fn=target)
    assert not call.cancelled
    assert call.cancel()

    assert call.cancelled

    call.run()

    assert not was_called.is_set()
    assert call.cancelled


def test_queued_call_cancel_after_start():
    was_called = threading.Event()
    can_continue = threading.Event()
    did_finish = threading.Event()

    def target():
        was_called.set()
        can_continue.wait()
        did_finish.set()
        return "bello"

    def thread_main(call):
        call.run()

    call = QueuedCall(fn=target)

    thread = threading.Thread(target=thread_main, args=(call,))
    thread.start()

    was_called.wait()
    call.cancel()
    assert call.cancelled

    # since it was cancelled after it started running, it should still run to completion.
    can_continue.set()
    did_finish.wait()
    thread.join()

    # but the promise should be marked as cancelled.
    assert call.promise.cancelled


def test_call_queue_basics():
    queue = CallQueue()

    call = QueuedCall(fn=lambda: "bello")
    queue.put(call)

    assert queue.statistics.queued_items == 1

    dequeued_call = queue.get()
    assert dequeued_call is call
    assert queue.statistics.dequeued_items == 1

    promise = dequeued_call.run()
    assert call.promise is promise
    assert promise.settled
    assert promise.result() == "bello"

    queue.shutdown_and_wait()

    assert queue.statistics.was_shutdown is True
    assert queue.statistics.was_waited is True


def test_call_queue_ordering():
    queue = CallQueue()

    results = []

    def target(n: int):
        results.append(n)

    queue.put(QueuedCall(fn=partial(target, 2)))
    queue.put_at_front(QueuedCall(fn=partial(target, 1)))
    queue.put(QueuedCall(fn=partial(target, 3)))
    queue.put_at_front(QueuedCall(fn=partial(target, 0)))
    queue.put(QueuedCall(fn=queue.shutdown_and_wait))

    for call in queue.stream():
        call.run()

    assert results == [0, 1, 2, 3]


def test_call_queue_shutdown():
    queue = CallQueue()

    queue.shutdown()
    assert queue.is_shutdown
    assert queue.statistics.was_shutdown is True
    assert queue.statistics.was_waited is False
    assert queue.statistics.was_terminated is False

    # Queuing a call after shutdown should raise an error
    call = QueuedCall(fn=lambda: None)
    with pytest.raises(queue.ShutDown):
        queue.put(call)

    assert call.promise.cancelled
    assert queue.statistics.rejected_items == 1

    # Getting a call after shutdown should raise ShutDown
    with pytest.raises(queue.ShutDown):
        queue.get()

    # Streaming calls after shutdown should yield no results
    assert len(list(queue.stream())) == 0

    # calling shutdown/terminate/etc. again should not raise an error
    queue.shutdown()
    queue.terminate()
    queue.shutdown_and_wait()

    # wait should return immediately
    queue.wait()


def test_call_queue_shutdown_with_pending_item():
    queue = CallQueue()
    call = QueuedCall(fn=lambda: None)
    queue.put(call)

    queue.shutdown()

    # Shutdown only closes the queue for new items, not for existing ones. The call should still be in the queue.
    assert not call.cancelled

    # And should still get processed by queue.get()
    dequeued_call = queue.get()
    assert dequeued_call is call
    assert not call.cancelled

    # Further calls should raise shutdown since there's no more items.
    with pytest.raises(queue.ShutDown):
        queue.get()

    assert queue.statistics.queued_items == 1
    assert queue.statistics.dequeued_items == 1
    assert queue.statistics.dequeued_items_after_shutdown == 1
    assert queue.statistics.was_shutdown is True

    # wait should return immediately.
    queue.wait()


def test_call_queue_terminate():
    queue = CallQueue()
    call = QueuedCall(fn=lambda: None)
    queue.put(call)

    queue.terminate()

    # Terminate closes the queue for new items and cancels all pending items.
    assert call.cancelled

    with pytest.raises(queue.ShutDown):
        queue.put(QueuedCall(fn=lambda: None))

    with pytest.raises(queue.ShutDown):
        queue.get()

    assert queue.statistics.queued_items == 1
    assert queue.statistics.dequeued_items == 0
    assert queue.statistics.rejected_items == 1
    assert queue.statistics.discarded_items == 1
    assert queue.statistics.was_shutdown is False
    assert queue.statistics.was_terminated is True

    # wait should return immediately.
    queue.wait()
