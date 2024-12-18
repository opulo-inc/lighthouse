# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading

from .async_worker import AsyncWorkerContext, create_async_worker
from .fura import Fura


def setup_test_worker(context: AsyncWorkerContext):
    handler_called = threading.Event()
    seen = set()

    async def test_command(name: str):
        return name

    async def test_event(name: str):
        result = await context.execute_command("test_command", name)
        seen.add(result)
        handler_called.set()

    context.register_command("test_command", test_command)
    context.listen("test_event", test_event)

    return handler_called, seen


def test_basics():
    fura = Fura()
    handler_called, seen = setup_test_worker(create_async_worker(fura, "test"))
    fura.start()

    p = fura.execute_command("test_command", "meep")
    assert p.result() == "meep"

    fura.fire_event("test_event", "moop")
    assert handler_called.wait()
    assert "moop" in seen

    fura.stop()


def test_call_soon():
    fura = Fura()
    worker = create_async_worker(fura, "test")
    fura.start()

    call_info = {}

    def callback(*args, **kwargs):
        call_info["args"] = args
        call_info["kwargs"] = kwargs
        call_info["thread_id"] = threading.current_thread().ident
        return 42

    r = worker.call_soon(callback, 1, 2, three=4)

    assert r.result() == 42
    assert call_info["args"] == (1, 2)
    assert call_info["kwargs"] == dict(three=4)

    # TODO: Figure out a better way to get at the thread info.
    assert call_info["thread_id"] == next(iter(fura._workers)).thread.id  # pyright: ignore[reportAttributeAccessIssue, reportPrivateUsage]

    fura.stop()
