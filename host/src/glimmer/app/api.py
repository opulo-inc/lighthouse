# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from aiohttp import web

from glimmer.base.aio.runner_thread import RunnerThread
from glimmer.base.jsonrpc.router import Router
from glimmer.base.jsonrpc.websocket_handler import JSONRPCWebSocketHandler
from glimmer.base.web.runner import WebAppRunner
from glimmer.base.web.websocket import WebSocketConnection


class APIServerSubsystem:
    router: Router
    _connection_count: int = 0
    _http_app_thread: RunnerThread | None = None

    def __init__(self):
        super().__init__()
        self.router = Router()

        self._http_app = web.Application()
        _ = self._http_app.add_routes(
            [
                web.get("/websocket", self._handle_connection),
            ]
        )

    def start(self):
        if self._http_app_thread:
            msg = "API server thread already created"
            raise RuntimeError(msg)

        runner = WebAppRunner(
            self._http_app,
            name="API",
        )

        self._http_app_thread = RunnerThread(
            runner,
            name="api-server",
        )
        self._http_app_thread.start()

        async def wait_for_ready():
            return await runner.ready.wait()

        self._http_app_thread.run_in_loop(wait_for_ready())

    def stop(self):
        if self._http_app_thread and not self._http_app_thread.stopped:
            self._http_app_thread.stop()

    @property
    def stopped(self):
        return self._http_app_thread and self._http_app_thread.stopped

    @property
    def error(self):
        if not self._http_app_thread:
            return None
        return self._http_app_thread.promise.error

    async def _handle_connection(self, request: web.Request):
        self._connection_count += 1
        return await WebSocketConnection(
            connection_id=self._connection_count,
            request=request,
            handler=JSONRPCWebSocketHandler(self.router),
        ).handle()
