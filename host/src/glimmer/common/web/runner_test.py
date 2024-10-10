# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
from typing import Any
from unittest import mock

import pytest
from aiohttp import web

from .runner import WebAppRunner


@pytest.fixture
def patched_loop(event_loop: asyncio.AbstractEventLoop) -> asyncio.AbstractEventLoop:
    # Borrowed from https://github.com/aio-libs/aiohttp/blob/0e91eb0bd94298e501084f245df44cc1772c49e5/tests/test_run_app.py#L62-L63
    server = mock.Mock()
    server.wait_closed = mock.AsyncMock()
    event_loop.create_server = mock.AsyncMock(return_value=server)
    unix_server = mock.Mock()
    unix_server.wait_closed = mock.AsyncMock(None)
    event_loop.create_unix_server = mock.AsyncMock(return_value=unix_server)
    return event_loop


def make_app():
    app = web.Application()
    startup_handler = mock.AsyncMock()
    app.on_startup.append(startup_handler)
    cleanup_handler = mock.AsyncMock()
    app.on_cleanup.append(cleanup_handler)
    return app, startup_handler, cleanup_handler


def test_run(patched_loop):
    app, startup, cleanup = make_app()

    runner = WebAppRunner(app, idle=mock.AsyncMock(side_effect=web.GracefulExit()), port=81222)
    task = patched_loop.create_task(runner())

    with pytest.raises(web.GracefulExit):
        patched_loop.run_until_complete(task)

    patched_loop.create_server.assert_called_with(
        mock.ANY, mock.ANY, 81222, ssl=None, backlog=128, reuse_address=None, reuse_port=None
    )
    startup.assert_called_once_with(app)
    cleanup.assert_called_once_with(app)

    assert not patched_loop.is_closed()


def test_run_with_startup_errors(patched_loop: asyncio.AbstractEventLoop):
    app, startup, cleanup = make_app()

    patched_loop.create_server = mock.Mock(side_effect=RuntimeError())

    runner = WebAppRunner(app)
    task = patched_loop.create_task(runner())

    with pytest.raises(RuntimeError):
        patched_loop.run_until_complete(task)

    startup.assert_called_once_with(app)
    cleanup.assert_called_once_with(app)


def test_run_with_inner_error(patched_loop: asyncio.AbstractEventLoop):
    app, startup, cleanup = make_app()

    runner = WebAppRunner(app, idle=mock.AsyncMock(side_effect=RuntimeError()))
    task = patched_loop.create_task(runner())

    with pytest.raises(RuntimeError):
        patched_loop.run_until_complete(task)

    startup.assert_called_once_with(app)
    cleanup.assert_called_once_with(app)


def test_run_cancels_pending_tasks(patched_loop: asyncio.AbstractEventLoop):
    app, _, _ = make_app()
    pending_task: Any = None

    async def on_startup(app):
        nonlocal pending_task
        loop = asyncio.get_event_loop()
        pending_task = loop.create_task(asyncio.sleep(1000))

    app.on_startup.append(on_startup)

    runner = WebAppRunner(app, idle=mock.AsyncMock(side_effect=web.GracefulExit()))

    with pytest.raises(web.GracefulExit):
        asyncio.run(runner())

    assert pending_task.cancelled()
