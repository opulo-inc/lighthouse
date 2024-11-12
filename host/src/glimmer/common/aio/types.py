# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
import concurrent.futures
from collections.abc import Awaitable, Callable, Coroutine
from typing import Any

type EitherFuture[T] = asyncio.Future[T] | concurrent.futures.Future[T]
type CoroutineLike[T] = Coroutine[Any, Any, T]
type CoroutineFunction[**P, R] = Callable[P, CoroutineLike[R]]
type AsyncFunction[**P, R] = Callable[P, Awaitable[R]]
