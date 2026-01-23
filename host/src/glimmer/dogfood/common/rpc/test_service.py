# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import functools
import inspect
from dataclasses import dataclass, field
from typing import override

from glimmer.common import jsonrpc
from glimmer.common.events import Emitter
from glimmer.common.jsonrpc.aiohttp import Dispatcher

from .marks import iter_controller_methods
from .service import Registrar


@dataclass(kw_only=True, slots=True, repr=False)
class TestService(Registrar):
    """A minimal RPC service implementation useful for tests that don't need a full server."""

    on_notify: Emitter[jsonrpc.Notification] = field(init=False, default_factory=Emitter)

    routes: dict[str, jsonrpc.AsyncMethod] = field(default_factory=dict)
    dispatcher: Dispatcher = field(init=False)

    def __post_init__(self):
        self.dispatcher = Dispatcher(routes=self.routes)

    @override
    def register(self, controller):
        for name, fn in iter_controller_methods(controller):
            if not inspect.iscoroutinefunction(fn):
                fn = self._wrap_sync(fn)  # noqa: PLW2901

            method = jsonrpc.AsyncMethod.create(fn=fn, name=name)
            self.routes[name] = method

    def _wrap_sync(self, fn: jsonrpc.SyncMethodFn) -> jsonrpc.AsyncMethodFn:
        @functools.wraps(fn)
        async def wrapper(*args, **kwargs):
            return fn(*args, **kwargs)

        return wrapper

    @override
    def notify(self, method, params):
        notification = jsonrpc.Notification(
            method=method,
            params=params,
        )

        self.on_notify.fire(notification)
