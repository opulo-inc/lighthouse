# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from typing import override

from aiohttp import web

from glimmer.base.aio.runner_thread import RunnerThread
from glimmer.base.jsonrpc.router import Router
from glimmer.base.jsonrpc.websocket_handler import JSONRPCWebSocketHandler
from glimmer.base.web.runner import WebAppRunner
from glimmer.base.web.websocket import WebSocketConnectionManager

from .subsystem import AbstractSubsystem


class RPCServerSubsystem(AbstractSubsystem):
    router: Router
    _manager: WebSocketConnectionManager
    _http_app: web.Application
    _http_runner: WebAppRunner
    _http_thread: RunnerThread | None = None

    def __init__(self):
        super().__init__()
        self.router = Router()
        self._manager = WebSocketConnectionManager()

    async def _handle_connection(self, request: web.Request):
        conn = self._manager.create(
            request=request,
            handler=JSONRPCWebSocketHandler(self.router),
        )
        return await conn.handle()

    @override
    def setup(self):
        self._http_app = web.Application()
        _ = self._http_app.add_routes(
            [
                web.get("/websocket", self._handle_connection),
            ]
        )

        self._http_runner = WebAppRunner(
            self._http_app,
            name="API",
        )

        self._http_thread = RunnerThread(
            self._http_runner,
            name="api-server",
        )

    @override
    def start(self):
        assert self._http_thread is not None

        self._http_thread.start()

        async def wait_for_ready():
            return await self._http_runner.ready.wait()

        self._http_thread.run_in_loop(wait_for_ready())

    @override
    def stop(self):
        if self._http_thread and not self._http_thread.stopped:
            self._http_thread.run_in_loop(self._manager.close_all())
            self._http_thread.stop()

    @property
    @override
    def started(self) -> bool:
        return self._http_thread is not None and self._http_thread.is_alive

    @property
    @override
    def stopped(self) -> bool:
        return self._http_thread is not None and self._http_thread.stopped

    @property
    @override
    def error(self) -> Exception | None:
        if not self._http_thread:
            return None
        return self._http_thread.promise.error
