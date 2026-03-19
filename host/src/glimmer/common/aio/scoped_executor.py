# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio
import concurrent.futures
import contextlib
import contextvars
import functools
from collections.abc import Callable

from glimmer.common import concurrent_futures_ext, logging


@contextlib.asynccontextmanager
async def scoped_executor(*, max_workers: int = 1, shutdown_timeout: float = 1):
    """A context manager that creates a `ThreadPoolExecutor` and ensures that is it properly shutdown when this context
    is exited, even in the case of cancellation.

    This is essentially a combination of the logic `asyncio` uses for its default executor, just allowing narrowly
    scoped usage with the same shutdown guarantees.

    Note that if containing task is cancelled, this will cancel all of the executor's pending tasks before shutting
    down. In the non-cancellation case, pending tasks will be allowed to complete up to the shutdown timeout, but no
    new tasks will be accepted after the context is exited.
    """
    with concurrent.futures.ThreadPoolExecutor(
        max_workers=max_workers,
        thread_name_prefix="aio.scoped_executor",
    ) as executor:
        log = logging.named("scoped_executor", executor=f"{id(executor):0x}")
        log.debug("executor started")

        did_shutdown = False

        try:
            yield executor

        except asyncio.CancelledError:
            log.debug("enclosing task cancelled, shutting down executor...")
            # NOTE: It's possible for *another* CancelledError to happen here as well, in which case, we don't want
            # the shutdown logic in `finally` to invoke `async_shutdown_executor` again since we're already doing it
            # here, so set the flag before using `await`.
            # Also note that in general, using shield like this can be an anti-pattern, since it creates a task
            # that may outlive the scope of this context manager. However, in the case of shutdown where we're mostly
            # attempting to reclaim resources and don't care about the result, it's acceptable.
            did_shutdown = True
            await asyncio.shield(
                concurrent_futures_ext.async_shutdown_executor(
                    executor=executor, timeout=shutdown_timeout, cancel_futures=True
                )
            )
            raise

        finally:
            # No need to shutdown if we already did in the case of cancellation, and in the non-cancellation case,
            # we'll do a normal shutdown which will wait for tasks to complete up to the timeout.
            if not did_shutdown:
                log.debug("enclosing context exited, shutting down executor")
                await concurrent_futures_ext.async_shutdown_executor(
                    executor=executor, timeout=shutdown_timeout, cancel_futures=False
                )


async def to_thread[**P, R](
    executor: concurrent.futures.Executor,
    func: Callable[P, R],
    /,
    *args: P.args,
    **kwargs: P.kwargs,
) -> R:
    """Same as `asyncio.to_thread`, but allows you to pass in an explicit executor instead of using the default one."""
    loop = asyncio.get_running_loop()
    ctx = contextvars.copy_context()
    call = functools.partial(ctx.run, func, *args, **kwargs)
    return await loop.run_in_executor(executor, call)
