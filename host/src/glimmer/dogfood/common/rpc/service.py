# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import inspect
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Final, Protocol, override

import aiohttp.web

from glimmer.common import jsonrpc, logging
from glimmer.common.aio.types import AsyncCoroutine, SyncFuture
from glimmer.common.events import Emitter
from glimmer.common.jsonrpc import aiohttp as aiojsonrpc
from glimmer.common.time_ext import time_ms
from glimmer.dogfood.common import lifespan, web
from glimmer.dogfood.common.background import Scheduler

from . import host_controller
from .marks import iter_controller_methods
from .tracker import Tracker


class Registrar(Protocol):
    def register(self, controller: object) -> None: ...
    def notify(self, method: str, params: jsonrpc.ParameterValues): ...


type TaskCreator = Callable[[AsyncCoroutine[None]], SyncFuture[None] | None]


@dataclass(repr=False, slots=True)
class Service(lifespan.SupportsLifespan, Registrar):
    webapp: aiohttp.web.Application
    create_notify_task: TaskCreator | None = None
    """Used to schedule the async function to send notifications to clients.

    NOTE: This must run on the same thread as the webapp.
    NOTE: If `None`, notifications will only be sent via `on_notify`.
    NOTE: This must handle the case of being called after the webapp has shut down, in which case it should drop the
        notification.
    """
    routes: dict[str, jsonrpc.AsyncMethod] = field(default_factory=dict)

    start_ms: Final[int] = field(init=False, default_factory=lambda: time_ms())
    log: Final[logging.Logger] = field(init=False, default_factory=lambda: logging.bind(prefix="rpc"))

    blocking_tracker: Final[Tracker] = field(init=False, default_factory=Tracker)
    dispatcher: aiojsonrpc.Dispatcher = field(init=False)

    on_notify: Emitter[jsonrpc.Notification] = field(init=False, default_factory=Emitter)
    """Event for when a notification is sent via `notify()`, fired before it's sent to any connected clients. This is useful for logging, metrics, and tests."""

    _ws: aiojsonrpc.WebSocketsPlugin = field(init=False)
    _http: aiojsonrpc.HTTPPlugin = field(init=False)
    _scheduler: Scheduler = field(init=False)

    def __post_init__(self):
        self.dispatcher = aiojsonrpc.Dispatcher(routes=self.routes)
        self._ws = aiojsonrpc.WebSocketsPlugin(dispatcher=self.dispatcher)
        self._ws.setup(self.webapp)
        self._http = aiojsonrpc.HTTPPlugin(dispatcher=self.dispatcher)
        self._http.setup(self.webapp)
        self._scheduler = Scheduler(
            name="rpc-sync",
            concurrency=1,
            shutdown_timeout=1,
        )

        host_controller.setup(self)

    @classmethod
    def create_with_server(cls, server: web.Server) -> Service:
        return cls(
            webapp=server.app,
            create_notify_task=server.try_create_task,
        )

    @property
    def client_count(self) -> int:
        return self._ws.connections.connection_count

    @override
    def lifespan(self):
        with lifespan.enter(self._scheduler):
            yield self

    @override
    def register(self, controller: object):
        for name, fn in iter_controller_methods(controller):
            self.register_method(fn=fn, name=name)

    def register_method(self, fn: jsonrpc.MethodFn, name: str | None = None) -> jsonrpc.AsyncMethod:
        if not inspect.iscoroutinefunction(fn):
            wrapped = self._scheduler.wrap(fn)
            wrapped_tracked = self.blocking_tracker.wrap(wrapped, name or fn.__name__)
            fn = wrapped_tracked

        method = jsonrpc.AsyncMethod.create(fn=fn, name=name)

        self.routes[method.name] = method

        return method

    @override
    def notify(self, method: str, params: jsonrpc.ParameterValues):
        notification = jsonrpc.Notification(
            method=method,
            params=params,
        )

        self.on_notify.fire(notification)

        if self.create_notify_task:
            self.create_notify_task(self._ws.notify(notification))
