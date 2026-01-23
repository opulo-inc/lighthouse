# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
import concurrent.futures
import inspect
import socket
from collections.abc import AsyncGenerator, Awaitable, Callable, Coroutine
from contextvars import Context
from typing import Any, Protocol, ReadOnly, TypedDict, TypeGuard

type SyncFuture[T] = concurrent.futures.Future[T]
type AsyncFuture[T] = asyncio.Future[T]
type EitherFuture[T] = asyncio.Future[T] | concurrent.futures.Future[T]
type AsyncCoroutine[T] = Coroutine[Any, Any, T]
type AsyncCoroutineFactory[**P, R] = Callable[P, AsyncCoroutine[R]]
type AsyncFunction[**P, R] = Callable[P, Awaitable[R]]
type DoneCallback[T = Any] = Callable[[asyncio.Future[T]], object]


class TaskFactory(Protocol):
    def __call__[T](
        self, coro: AsyncCoroutine[T], *, name: str | None = None, context: Context | None = None
    ) -> asyncio.Task[T]: ...


class ExceptionHandlerContext(TypedDict, total=False):
    message: ReadOnly[str]
    exception: ReadOnly[BaseException]
    future: ReadOnly[asyncio.Future]
    task: ReadOnly[asyncio.Task]
    handle: ReadOnly[asyncio.Handle]
    protocol: ReadOnly[asyncio.Protocol]
    transport: ReadOnly[asyncio.Transport]
    socket: ReadOnly[socket.socket]
    source_traceback: ReadOnly[Any]
    handle_traceback: ReadOnly[Any]
    asyncgen: ReadOnly[AsyncGenerator]


type ExceptionHandler = Callable[[asyncio.AbstractEventLoop, ExceptionHandlerContext], object]


def is_async_function(fn) -> TypeGuard[AsyncFunction[..., Any]]:
    return inspect.iscoroutinefunction(fn)
