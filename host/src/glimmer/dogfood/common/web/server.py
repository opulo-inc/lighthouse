# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import concurrent.futures
from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import Final, override

from aiohttp import web

from glimmer.common import logging
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.aio.types import AsyncCoroutine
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

    def run_in_loop[T](self, coro: AsyncCoroutine[T]) -> T:
        return self.thread.run_in_loop(coro)

    def run_in_loop_future[T](self, coro: AsyncCoroutine[T]) -> concurrent.futures.Future[T]:
        return self.thread.run_in_loop_future(coro)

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
