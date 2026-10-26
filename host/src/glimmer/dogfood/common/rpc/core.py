# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Iterable
from dataclasses import dataclass, field
from typing import Any, Final

from glimmer.common import jsonrpc, logging
from glimmer.common.jsonrpc import aiohttp as jsonrpc_aiohttp

from . import marks
from .blocking import IPortal, Tracker, is_blocking
from .notifications import Notifications

type Notify = Callable[[str, Any], None]


@dataclass(slots=True, repr=False)
class Core:
    """Composes the lower-level `jsonrpc.aiohttp`, routes, and `Notifiers` into a single object that
    can be used by both the HTTP-server backed `Service` and the lighter-weight `ServiceStub`."""

    portal: IPortal

    routes: dict[str, jsonrpc.AsyncMethod] = field(default_factory=dict)
    notifications: Notifications = field(default_factory=Notifications)
    transparent_exceptions: bool = False

    log: Final[logging.Logger] = field(init=False, default_factory=lambda: logging.named("rpc.core"))

    def register(self, controller: object, *, prefix: str | None = None):
        if not isinstance(controller, Iterable):
            controllers = [controller]
        else:
            controllers = controller

        for c in controllers:
            for name, fn in marks.methods(c):
                self.register_method(fn=fn, name=marks.join_prefix(prefix, name))

    def register_method(self, fn: jsonrpc.MethodFn, name: str | None = None) -> jsonrpc.AsyncMethod:
        if is_blocking(fn):
            fn = self.portal.wrap(fn, name or fn.__name__)

        method = jsonrpc.AsyncMethod.create(fn=fn, name=name)

        self.routes[method.name] = method

        return method

    def notify(self, name: str, value: Any):
        self.notifications.notify(name=name, value=value)

    @property
    def blocking_tracker(self) -> Tracker:
        return self.portal.tracker

    async def handle(self, request: str) -> str:
        return await jsonrpc_aiohttp.handle(routes=self.routes, request=request)

    async def dispatch(self, request: jsonrpc.Request) -> jsonrpc.Response:
        return await jsonrpc_aiohttp.dispatch(
            routes=self.routes,
            request=request,
            transparent_exceptions=self.transparent_exceptions,
        )
