# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from aiohttp import web

from glimmer.common import logging
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.events import Emitter
from glimmer.common.jsonrpc.messages import Notification
from glimmer.common.jsonrpc.method import MethodFn
from glimmer.common.jsonrpc.types import ParameterValues
from glimmer.common.jsonrpc.websocket import WSJSONRPCPlugin, setup_ws_jsonrpc
from glimmer.common.web.runner import WebAppRunner
from glimmer.dogfood2.common.lifespan import SupportsLifespan

from .routing import register_controller


@dataclass(repr=False, slots=True)
class Service(SupportsLifespan):
    shutdown_timeout: float = 0.1
    webapp: web.Application = field(init=False)
    runner: WebAppRunner = field(init=False)
    jsonrpc: WSJSONRPCPlugin = field(init=False)
    thread: RunnerThread = field(init=False)
    log: logging.Logger = field(init=False, default_factory=lambda: logging.bind(prefix="rpc"))

    on_notify: Emitter[Notification] = field(init=False, default_factory=Emitter)
    """Event for when a notification is sent via `notify()`, fired before it's sent to any connected clients. This is useful for logging, metrics, and tests."""

    def __post_init__(self):
        self.webapp = web.Application()
        self.runner = WebAppRunner(self.webapp, log=self.log)
        self.jsonrpc = setup_ws_jsonrpc(self.webapp)
        self.thread = RunnerThread(self.runner, daemon=True, name_="rpc")
        self.webapp.add_routes(
            [
                web.get("/", self.hello),
            ]
        )

    @override
    def lifespan(self):
        self.thread.start()
        try:
            yield self
        finally:
            self.thread.stop(timeout=self.shutdown_timeout)

    def register_method(self, fn: MethodFn, name: str | None = None):
        self.jsonrpc.router.register_function(fn=fn, name=name)

    def register_controller(self, controller: object):
        register_controller(controller=controller, router=self.jsonrpc.router)

    def notify(self, method: str, params: ParameterValues):
        if not self.thread.was_started:
            return False

        if not self.thread.is_alive:
            msg = "attempted notify() after thread is dead"
            raise RuntimeError(msg)

        notification = Notification(
            method=method,
            params=params,
        )

        self.on_notify.fire(notification)

        self.thread.run_in_loop_future(self.jsonrpc.notify(notification))

        return True

    async def hello(self, request: web.Request):
        return web.Response(text="Hello")
