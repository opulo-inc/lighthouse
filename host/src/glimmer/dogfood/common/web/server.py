# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Final, override

import aiohttp_cors
from aiohttp import web

from glimmer.common import logging
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.aio.types import AsyncCoroutine, SyncFuture
from glimmer.common.web.runner import WebAppRunner
from glimmer.dogfood.common.lifespan import SupportsLifespan


@dataclass(repr=False, slots=True)
class Server(SupportsLifespan):
    host: Final[str] = "0.0.0.0"
    port: Final[int] = 8080
    ready_timeout: Final[float] = 1.0
    shutdown_timeout: Final[float] = 0.1
    app: Final[web.Application] = field(default_factory=web.Application)

    runner: WebAppRunner = field(init=False)
    thread: RunnerThread = field(init=False)
    log: logging.Logger = field(init=False, default_factory=lambda: logging.bind(prefix="web"))

    def __post_init__(self):
        self.runner = WebAppRunner(
            app=self.app,
            host=self.host,
            port=self.port,
            log=self.log,
            shutdown_timeout=self.shutdown_timeout,
        )
        self.thread = RunnerThread(
            self.runner,
            daemon=True,
            name_="web",
        )

        cors = aiohttp_cors.setup(
            self.app,
            defaults={
                "*": aiohttp_cors.ResourceOptions(
                    allow_credentials=True,
                    expose_headers="*",
                    allow_headers="*",
                )
            },
        )

        async def apply_cors(app: web.Application):
            for route in app.router.routes():
                cors.add(route)

        self.app.on_startup.append(apply_cors)

        self.app.add_routes(
            [
                web.get("/", self.handle_root),
            ]
        )

    @property
    def is_running(self) -> bool:
        return self.thread.is_alive

    @property
    def was_started(self) -> bool:
        return self.thread.was_started

    @property
    def url(self):
        return f"http://{self.host}:{self.port}/"

    def _ensure_loop(self):
        # TODO: This is a band-aid for now, which mostly exists for the benefit of `try_create_task` to avoid
        # returning a future that would error when awaited if the server isn't running, which is directly useful
        # for RPC's `notify()`. This should be replaced by RunnerThread providing this in a more robust way, like
        # via Joro's `Portal`.
        if not self.thread.is_alive:
            msg = "thread isn't running"
            raise asyncio.InvalidStateError(msg)
        if self.thread.loop.is_closed():
            msg = "loop is closed"
            raise asyncio.InvalidStateError(msg)

    def create_task[T](self, coro: AsyncCoroutine[T]) -> SyncFuture[T]:
        self._ensure_loop()
        return self.thread.run_in_loop_future(coro)

    def try_create_task[T](self, coro: AsyncCoroutine[T]) -> SyncFuture[T] | None:
        """Like `run_in_loop_future`, but returns `None` if the server isn't running or the loop is closed instead of
        returning a promise that would resolve into a `RuntimeError`.

        Additionally closes the coroutine if the server isn't running to avoid "coroutine was never awaited" warnings.
        """
        try:
            return self.create_task(coro)
        except asyncio.InvalidStateError:
            coro.close()
            return None

    @override
    def lifespan(self):
        self.thread.start()

        try:
            if not self.runner.sync_ready.wait(timeout=self.ready_timeout):
                msg = f"web server failed to start within {self.ready_timeout:0.2f}s"
                raise RuntimeError(msg)

            yield self

        finally:
            self.thread.stop(timeout=self.shutdown_timeout)

    @property
    def route_info(self) -> Iterable[tuple[str, str]]:
        for route in self.app.router.routes():
            path = route.resource.canonical if route.resource else route.get_info().get("path", "<unknown>")
            yield (route.method, path)

    async def handle_root(self, request: web.Request):
        return web.Response(text="Hello")
