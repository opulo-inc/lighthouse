# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import override

from aiohttp import web

from glimmer.common import logging
from glimmer.common.aio.runner_thread import RunnerThread
from glimmer.common.jsonrpc.websocket import WSJSONRPCPlugin, setup_ws_jsonrpc
from glimmer.common.web.runner import WebAppRunner
from glimmer.dogfood2.common.lifespan import SupportsLifespan


@dataclass(repr=False)
class RPCServerService(SupportsLifespan):
    shutdown_timeout: float = 0.1
    app: web.Application = field(init=False)
    runner: WebAppRunner = field(init=False)
    rpc: WSJSONRPCPlugin = field(init=False)
    thread: RunnerThread = field(init=False)
    log: logging.Logger = field(init=False, default_factory=lambda: logging.bind(prefix="rpc"))

    def __post_init__(self):
        self.app = web.Application()
        self.runner = WebAppRunner(self.app, log=self.log)
        self.jsonrpc = setup_ws_jsonrpc(self.app)
        self.thread = RunnerThread(self.runner, daemon=True, name_="rpc")
        self.app.add_routes(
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

    async def hello(self, request: web.Request):
        return web.Response(text="Hello")
