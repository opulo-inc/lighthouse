# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import asyncio
import threading

from .asyncio import IAsyncIOServiceContext, create_asyncio_service
from .fura import Fura


def setup_asyncio_service(context: IAsyncIOServiceContext):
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

    async def run():
        while True:  # noqa: ASYNC110
            await asyncio.sleep(0)

    context.async_run = run

    return handler_called, seen


def test_basics():
    fura = Fura()
    handler_called, seen = setup_asyncio_service(create_asyncio_service(fura, "test"))
    fura.start()

    p = fura.execute_command("test_command", "meep")
    assert p.result() == "meep"

    fura.fire_event("test_event", "moop")
    assert handler_called.wait()
    assert "moop" in seen

    fura.stop()
