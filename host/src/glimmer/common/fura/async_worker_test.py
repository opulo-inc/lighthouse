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
