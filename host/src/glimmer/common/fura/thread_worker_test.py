# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import threading

from .fura import Fura
from .thread_worker import create_thread_worker


def test_basics():
    fura = Fura()
    worker = create_thread_worker(fura, "test")
    fura.start()

    try:
        handler_called = threading.Event()
        seen = set()

        def test_command(name: str):
            return name

        def test_event(name: str):
            result = worker.execute_command("test_command", name).result()
            seen.add(result)
            handler_called.set()

        worker.register_command("test_command", test_command)
        worker.listen("test_event", test_event)

        p = fura.execute_command("test_command", "meep")
        assert p.result() == "meep"

        fura.fire_event("test_event", "moop")
        assert handler_called.wait()
        assert "moop" in seen

    finally:
        fura.stop()


def test_call_soon():
    fura = Fura()
    worker = create_thread_worker(fura, "test")
    fura.start()

    try:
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
        assert call_info["thread_id"] == list(fura._workers)[0].thread.id  # type: ignore  # noqa: RUF015

    finally:
        fura.stop()
