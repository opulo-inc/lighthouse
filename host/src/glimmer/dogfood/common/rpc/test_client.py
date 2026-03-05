# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import contextlib
import itertools
from collections.abc import AsyncGenerator, Iterator
from dataclasses import dataclass, field
from typing import Any, ClassVar, Final, Literal, cast, overload

import aiohttp

from glimmer.common import jsonrpc
from glimmer.common.aio.types import AsyncCoroutineFactory
from glimmer.common.jsonrpc.aio import CapturedNotifications, capture_notifications
from glimmer.dogfood.common import web

from .blocking import PortalStub
from .core import Core
from .service import Service

type ControllerInstanceOrType = object | type


@contextlib.asynccontextmanager
async def create_test_client(
    service_or_controller: ServiceStub | ControllerInstanceOrType | Iterator[ControllerInstanceOrType], /
) -> AsyncGenerator[TestClient]:
    """Creates a `TestClient` for the given service or controller.

    If a controller or iterable of controllers is given, they will be registered on a new TestService instance.

    This is the simplest way to create a client for use in tests, since it doesn't require setting up a server or
    making actual network requests, but it exercises the least amount of the RPC stack.
    """
    match service_or_controller:
        case ServiceStub() as service:
            pass
        case _ as controllers:
            service = ServiceStub()

            if not isinstance(controllers, Iterator):
                controllers = [controllers]

            for controller in controllers:
                match controller:
                    case type() as controller_cls:
                        service.register(controller_cls())
                    case _:
                        service.register(controller)

    async with _create_client(service.core, dispatcher=service.core.dispatch) as client:
        yield client


@contextlib.asynccontextmanager
async def create_server_test_client(server: web.Server, service: Service, /) -> AsyncGenerator[TestClient]:
    """Creates a `TestClient` that dispatches requests using the running server's event loop, without making actual
    network requests. This exercises more of the RPC stack than `create_client`, but not as much as
    `create_http_client`."""
    dispatcher = _ServerLoopDispatcher(server=server, dispatch=service.core.dispatch)
    async with _create_client(service.core, dispatcher=dispatcher) as client:
        yield client


@contextlib.asynccontextmanager
async def create_http_test_client(server: web.Server, service: Service, /) -> AsyncGenerator[TestClient]:
    """Creates a `TestClient` that sends requests over HTTP to the given server. This exercises the full RPC stack,
    including serialization and the HTTP transport.

    NOTE: Notifications still bypass the HTTP transport and are sent directly from the service's notifiers to the
    client, just to avoid the complexity of creating a websocket client in tests.
    """
    async with aiohttp.ClientSession(base_url=server.url) as session:
        dispatcher = _HTTPDispatcher(server=server, session=session)
        async with _create_client(service.core, dispatcher=dispatcher) as client:
            yield client


@contextlib.asynccontextmanager
async def _create_client(core: Core, dispatcher: _Dispatcher) -> AsyncGenerator[TestClient]:
    client = TestClient(core=core, dispatcher_=dispatcher)

    async with client.capture_notifications():
        yield client


@dataclass(repr=False, slots=True)
class TestClient:
    """A test client for interacting with RPC services in tests."""

    __test__: ClassVar[Literal[False]] = False

    core: Final[Core]
    dispatcher_: Final[_Dispatcher]

    notifications: Final[CapturedNotifications] = field(default_factory=CapturedNotifications, init=False)
    id_: Final[Iterator[int]] = field(default_factory=itertools.count, init=False)

    @contextlib.asynccontextmanager
    async def capture_notifications(self):
        async with capture_notifications(self.core.notifications(), self.notifications):
            yield self

    async def wait_for_notifications(self, count: int | None = None):
        await self.notifications.wait(count=count)

    async def call_with_response(
        self, method: str, params: jsonrpc.ParameterValues | None = None
    ) -> jsonrpc.OkResponse:
        response = await self.dispatcher_(
            jsonrpc.Request(
                id=next(self.id_),
                method=method,
                params=params,
            )
        )

        await self.wait_for_notifications()

        assert response is not None, f"expected response from {method}"

        if isinstance(response, jsonrpc.ErrResponse):
            raise response.as_exception()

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

        return response.decode_result(result_type)


type _Dispatcher = AsyncCoroutineFactory[[jsonrpc.Request], jsonrpc.Response]


@dataclass(repr=False, slots=True)
class _ServerLoopDispatcher:
    """A dispatcher that runs in the server's event loop, used to dispatch requests from a TestClient to a running
    `web.Server` instance. This exercises more than going straight through the service's dispatcher, since it has to
    run in the server's event loop, but it still doesn't use actual network connections or go through serialization."""

    server: Final[web.Server]
    dispatch: Final[AsyncCoroutineFactory[[jsonrpc.Request], jsonrpc.Response]]

    async def __call__(self, request: jsonrpc.Request) -> jsonrpc.Response:
        # NOTE: Server is an event loop running in another thread, so we use create_task to run the dispatch in that
        # event loop and wait for the result here.
        response = self.server.create_task(self.dispatch(request))

        # HACK: Technically we should call this in a worker thread to avoid blocking the server's event loop, but
        # this is fine for tests.
        return response.result()


@dataclass(repr=False, slots=True)
class _HTTPDispatcher:
    """A dispatcher that sends requests over HTTP to a running `web.Server` instance, used to test the full stack from
    a TestClient to a running server, including the serialization layer."""

    server: Final[web.Server]
    session: Final[aiohttp.ClientSession]

    async def __call__(self, request: jsonrpc.Request) -> jsonrpc.Response:
        async with self.session.post("/rpc", data=request.encode()) as resp:
            text = await resp.text()
            decoded = jsonrpc.decode_response(text)
            return decoded


@dataclass(kw_only=True, slots=True, repr=False)
class ServiceStub:
    """A minimal RPC service implementation useful for tests that don't need a full server."""

    core: Core = field(init=False)

    def __post_init__(self):
        self.core = Core(
            portal=PortalStub(),
            transparent_exceptions=True,
        )

    def register(self, controller: object) -> None:
        self.core.register(controller)

    async def notifications(self) -> AsyncGenerator[jsonrpc.Notification]:
        async for notification in self.core.notifications():
            yield notification
