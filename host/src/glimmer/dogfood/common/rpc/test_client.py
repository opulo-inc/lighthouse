# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import itertools
from collections.abc import Iterator
from dataclasses import dataclass, field
from typing import Any, Final, cast, overload

from glimmer.common import jsonrpc

from .captured_notifications import CapturedNotifications
from .service import Service
from .test_service import TestService


def _counter():
    return itertools.count(0)


@dataclass(repr=False, slots=True)
class TestClient:
    """Test client to use with an rpc.TestService instance, a bit faster and more lightweight than spinning up a full
    server."""

    service: Final[TestService]
    notifications: CapturedNotifications = field(default_factory=lambda: CapturedNotifications())
    id_: Iterator[int] = field(default_factory=_counter)

    def __post_init__(self):
        self.service.on_notify.add_listener(self.notifications.add)

    async def call_with_response(self, method: str, params: jsonrpc.ParameterValues | None = None) -> jsonrpc.Response:
        response = await self.service.router.dispatch(
            jsonrpc.Request(
                id=next(self.id_),
                method=method,
                params=params,
            )
        )

        assert response is not None, f"expected response from {method}"

        response.raise_for_error()

        return response

    @overload
    async def call(
        self,
        method: str,
        params: jsonrpc.ParameterValues | None = None,
    ) -> Any: ...

    @overload
    async def call[T](
        self,
        method: str,
        params: jsonrpc.ParameterValues | None = None,
        *,
        result_type: type[T],
    ) -> T: ...

    async def call[T](
        self,
        method: str,
        params: jsonrpc.ParameterValues | None = None,
        *,
        result_type: type[T] | None = None,
    ) -> T:
        response = await self.call_with_response(method=method, params=params)

        if result_type is None:
            return cast(Any, response.result)

        return response.result_as(result_type)


@dataclass(repr=False, slots=True)
class LiveTestClient:
    """Test client to use with a full, running `rpc.Service` instance."""

    service: Final[Service]
    notifications: CapturedNotifications = field(default_factory=lambda: CapturedNotifications())
    id_: Iterator[int] = field(default_factory=_counter)

    def __post_init__(self):
        self.service.on_notify.add_listener(self.notifications.add)

    def call_with_response(self, method: str, params: jsonrpc.ParameterValues | None = None) -> jsonrpc.Response:
        response = self.service.thread.run_in_loop(
            self.service.jsonrpc.router.dispatch(
                jsonrpc.Request(
                    id=next(self.id_),
                    method=method,
                    params=params,
                )
            )
        )

        assert response is not None, f"expected response from {method}"

        response.raise_for_error()

        return response

    @overload
    def call(
        self,
        method: str,
        params: jsonrpc.ParameterValues | None = None,
    ) -> Any: ...

    @overload
    def call[T](
        self,
        method: str,
        params: jsonrpc.ParameterValues | None = None,
        *,
        result_type: type[T],
    ) -> T: ...

    def call[T](
        self,
        method: str,
        params: jsonrpc.ParameterValues | None = None,
        *,
        result_type: type[T] | None = None,
    ) -> T:
        response = self.call_with_response(method=method, params=params)

        if result_type is None:
            return cast(Any, response.result)

        return response.result_as(result_type)
