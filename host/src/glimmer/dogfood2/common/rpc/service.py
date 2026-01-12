# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import itertools
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Final, overload, override

from aiohttp import web

from glimmer.common import logging
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.jsonrpc.messages import Notification, Request, Response
from glimmer.common.jsonrpc.method import MethodFn
from glimmer.common.jsonrpc.types import ParameterValues
from glimmer.common.jsonrpc.websocket import WSJSONRPCPlugin, setup_ws_jsonrpc
from glimmer.common.web.runner import WebAppRunner
from glimmer.dogfood2.common.lifespan import SupportsLifespan

from .routing import register_controller


@dataclass(repr=False, slots=True)
class RPCServerService(SupportsLifespan):
    shutdown_timeout: float = 0.1
    webapp: web.Application = field(init=False)
    runner: WebAppRunner = field(init=False)
    jsonrpc: WSJSONRPCPlugin = field(init=False)
    thread: RunnerThread = field(init=False)
    log: logging.Logger = field(init=False, default_factory=lambda: logging.bind(prefix="rpc"))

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

    def notify(self, notification: Notification):
        if not self.thread.was_started:
            return

        if not self.thread.is_alive:
            msg = "attempted notify() after thread is dead"
            raise RuntimeError(msg)

        self.thread.run_in_loop_future(
            self.jsonrpc.notify(
                notification,
            )
        )

    async def hello(self, request: web.Request):
        return web.Response(text="Hello")


@dataclass(repr=False, slots=True)
class RPCTestClient:
    server: Final[RPCServerService]
    id_: Iterator[int] = field(
        default_factory=lambda: itertools.count(0),
    )

    def call_with_response(self, method: str, params: ParameterValues | None = None) -> Response | None:
        return self.server.thread.run_in_loop(
            self.server.jsonrpc.router.dispatch(
                Request(
                    id=next(self.id_),
                    method=method,
                    params=params,
                )
            )
        )

    @overload
    def call(self, method: str, params: ParameterValues | None = None, /) -> None: ...
    @overload
    def call[T](self, type_: type[T], method: str, params: ParameterValues | None = None, /) -> T: ...

    def call(
        self,
        type_or_method: type | str,
        method_or_params: str | ParameterValues | None = None,
        params_or_unset: ParameterValues | None = None,
        /,
    ):
        match (type_or_method, method_or_params, params_or_unset):
            case (type() as type_, str() as method, params):
                pass
            case (str() as method, params, None):
                type_ = None
                pass
            case _:
                raise TypeError()

        response = self.call_with_response(method=method, params=params)
        assert response is not None, f"expected response from {method}"

        assert not response.is_error, f"unexpected error from {method}: {response.error}"

        if type_ is not None:
            assert isinstance(response.result, type_), (
                f"unexpected result type from {method}: expected {type_.__name__}, got {type(response.result).__name__}"
            )

        return response.result
