# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final, override

import aiohttp.web

from glimmer.common import lifespan
from glimmer.common.background import Scheduler, noop_exception_handler
from glimmer.common.jsonrpc import aiohttp as aiohttp_jsonrpc
from glimmer.common.time_ext import time_ms
from glimmer.dogfood.common import web

from . import meta_controller
from .blocking import Portal
from .core import Core


@dataclass(repr=False, slots=True)
class Service(lifespan.SupportsLifespan):
    webapp: aiohttp.web.Application

    core: Core = field(init=False)

    start_ms: Final[int] = field(init=False, default_factory=time_ms)

    _http: aiohttp_jsonrpc.HTTPPlugin = field(init=False)
    _scheduler: Scheduler = field(init=False)
    _ws_notifications: aiohttp_jsonrpc.WebsocketNotifications = field(init=False)

    def __post_init__(self):
        self._scheduler = Scheduler(
            name="rpc-sync",
            concurrency=1,
            shutdown_timeout=1,
            # Since all background jobs are tied to requests and thus observed, we don't need to log unhandled
            # exceptions.
            exception_handler=noop_exception_handler,
        )

        self.core = Core(
            portal=Portal(
                scheduler=self._scheduler,
            ),
        )

        self._http = aiohttp_jsonrpc.HTTPPlugin(routes=self.core.routes)
        self._http.setup(self.webapp)

        self._ws_notifications = aiohttp_jsonrpc.WebsocketNotifications(subscribe=self.core.notifiers.subscribe)
        self._ws_notifications.setup_app(self.webapp)

        meta_controller.setup(self)

    @classmethod
    def create_with_server(cls, server: web.Server) -> Service:
        return cls(webapp=server.app)

    @override
    def lifespan(self):
        with lifespan.enter(self._scheduler):
            yield self

    @property
    def connected_clients_count(self) -> int:
        return len(self._ws_notifications.connections.connections)

    def register(self, controller: object, *, prefix: str | None = None) -> None:
        self.core.register(controller, prefix=prefix)
