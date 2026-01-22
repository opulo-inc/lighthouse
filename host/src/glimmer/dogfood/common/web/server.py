# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass, field
from typing import override

from aiohttp import web

from glimmer.common import logging
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.aio.types import AsyncCoroutine, EitherFuture
from glimmer.common.web.runner import WebAppRunner
from glimmer.dogfood.common.lifespan import SupportsLifespan


@dataclass(repr=False, slots=True)
class Server(SupportsLifespan):
    shutdown_timeout: float = 0.1
    app: web.Application = field(init=False)
    runner: WebAppRunner = field(init=False)
    thread: RunnerThread = field(init=False)
    log: logging.Logger = field(init=False, default_factory=lambda: logging.bind(prefix="web"))

    def __post_init__(self):
        self.app = web.Application()
        self.runner = WebAppRunner(self.app, log=self.log)
        self.thread = RunnerThread(self.runner, daemon=True, name_="web")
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

    def run_in_loop[T](self, coro: AsyncCoroutine[T]) -> T:
        return self.thread.run_in_loop(coro)

    def run_in_loop_future[T](self, coro: AsyncCoroutine[T]) -> EitherFuture[T]:
        return self.thread.run_in_loop_future(coro)

    @override
    def lifespan(self):
        self.thread.start()
        try:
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
