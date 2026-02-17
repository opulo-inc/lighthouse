# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import AsyncGenerator
from dataclasses import dataclass, field
from typing import Final, Protocol, override

from glimmer.common import jsonrpc, logging
from glimmer.common.aio.itertools_ext import amerge
from glimmer.common.jsonrpc import aiohttp as jsonrpc_aiohttp

from . import marks
from .blocking import IPortal, Tracker, is_blocking


class IRegistrar(Protocol):
    def register(self, controller: object) -> None: ...


@dataclass(kw_only=True, slots=True)
class Notifiers:
    _notifiers: dict[str, marks.NotifierMethod] = field(default_factory=dict)

    def register(self, fn: marks.NotifierMethod, name: str | None = None):
        name = name or fn.__name__
        self._notifiers[name] = fn

    async def one(self, name: str) -> AsyncGenerator[jsonrpc.Notification]:
        method = self._notifiers[name]

        async for event in method():
            notification = jsonrpc.Notification(
                name=name,
                value=event,
            )
            yield notification

    async def all(self) -> AsyncGenerator[jsonrpc.Notification]:
        gens = [self.one(name) for name in self._notifiers]

        async for event in amerge(*gens):
            yield event


@dataclass(slots=True, repr=False)
class Core(IRegistrar):
    """Composes the lower-level `jsonrpc.aiohttp.Dispatcher`, routes, and `Notifiers` into a single object that
    can be used by both the HTTP-server backed `Service` and the lighter-weight `TestService`."""

    portal: IPortal

    routes: dict[str, jsonrpc.AsyncMethod] = field(default_factory=dict)
    notifiers: Notifiers = field(default_factory=Notifiers)

    log: Final[logging.Logger] = field(init=False, default_factory=lambda: logging.bind(prefix="rpc"))

    @override
    def register(self, controller: object):
        for name, fn in marks.methods(controller):
            self.register_method(fn=fn, name=name)

        for name, fn in marks.notifiers(controller):
            self.register_notifier(fn=fn, name=name)

    def register_method(self, fn: jsonrpc.MethodFn, name: str | None = None) -> jsonrpc.AsyncMethod:
        if is_blocking(fn):
            fn = self.portal.wrap(fn, name or fn.__name__)

        method = jsonrpc.AsyncMethod.create(fn=fn, name=name)

        self.routes[method.name] = method

        return method

    def register_notifier(self, fn: marks.NotifierMethod, name: str | None = None):
        self.notifiers.register(fn=fn, name=name)

    @property
    def blocking_tracker(self) -> Tracker:
        return self.portal.tracker

    async def handle(self, request: str) -> str:
        return await jsonrpc_aiohttp.handle(routes=self.routes, request=request)

    async def dispatch(self, request: jsonrpc.Request) -> jsonrpc.Response:
        return await jsonrpc_aiohttp.dispatch(routes=self.routes, request=request)

    def notifications(self) -> AsyncGenerator[jsonrpc.Notification]:
        return self.notifiers.all()
