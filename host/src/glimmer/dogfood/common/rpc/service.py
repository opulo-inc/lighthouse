# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Protocol, override

import glimmer.dogfood.common.web
from glimmer.common import jsonrpc, logging
from glimmer.common.events import Emitter
from glimmer.dogfood.common.lifespan import SupportsLifespan

from .routing import register_controller


class Registrar(Protocol):
    def register(self, controller: object) -> None: ...
    def notify(self, method: str, params: jsonrpc.ParameterValues) -> bool: ...


@dataclass(repr=False, slots=True)
class Service(SupportsLifespan, Registrar):
    server: glimmer.dogfood.common.web.Server

    router: jsonrpc.Router = field(default_factory=jsonrpc.Router)
    log: logging.Logger = field(init=False, default_factory=lambda: logging.bind(prefix="rpc"))

    on_notify: Emitter[jsonrpc.Notification] = field(init=False, default_factory=Emitter)
    """Event for when a notification is sent via `notify()`, fired before it's sent to any connected clients. This is useful for logging, metrics, and tests."""

    _ws: jsonrpc.WSJSONRPCPlugin = field(init=False)
    _http: jsonrpc.HTTPJSONRPCPlugin = field(init=False)

    def __post_init__(self):
        self._ws = jsonrpc.WSJSONRPCPlugin(router=self.router)
        self._ws.setup(self.server.app)
        self._http = jsonrpc.HTTPJSONRPCPlugin(router=self.router)
        self._http.setup(self.server.app)

    @override
    def lifespan(self):
        yield self

    def register_method(self, fn: jsonrpc.MethodFn, name: str | None = None):
        self.router.register_function(fn=fn, name=name)

    @override
    def register(self, controller: object):
        register_controller(controller=controller, router=self.router)

    @override
    def notify(self, method: str, params: jsonrpc.ParameterValues):
        if not self.server.was_started:
            return False

        if not self.server.is_running:
            msg = "attempted notify() after server is dead"
            raise RuntimeError(msg)

        notification = jsonrpc.Notification(
            method=method,
            params=params,
        )

        self.on_notify.fire(notification)

        self.server.run_in_loop_future(self._ws.notify(notification))

        return True
