# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
import contextlib
from collections.abc import AsyncGenerator

from .types import AsyncCoroutine


@contextlib.asynccontextmanager
async def background_task[V](coro: AsyncCoroutine[V]) -> AsyncGenerator[asyncio.Task[V]]:
    """A context manager that starts a long-running task and ensures it is cancelled and awaited on exit.

    This avoids the usual problems associated with "fire-and-forget" background tasks in asyncio, since the
    task's lifetime is limited to the context manager's scope, and the task will always be properly cancelled and
    awaited.
    """
    async with asyncio.TaskGroup() as tg:
        task = tg.create_task(coro)
        try:
            yield task
        finally:
            task.cancel()


async def cancel_and_wait(*tasks: asyncio.Task | None, loop: asyncio.AbstractEventLoop | None = None) -> None:
    """
    Cancels the given tasks and then awaits completion of all tasks.

    In asyncio, cancelling a task does not mean that the task has actually run to completion. `Task.cancel()` merely
    arranges for `CancelledError` to be raised the next time the task is resumed. Because of this, it's possible to
    leak resources or silently error if the completion is not waited.

    This helper resolves this by cancelling the tasks *and* waiting for them to complete.

    If all tasks complete as expected with a `CancelledError`, this returns `None`.

    Otherwise, this raises an `ExceptionGroup`. The group will contain an exception for every task that did not raise
    a `CancelledError` as expected. If the task raised an exception, the exception will be added directly to the group.
    If the task completes successfully despite being cancelled, an `InvalidStateError` is added to the group.

    If this coroutine is cancelled, it will honor the contract and re-raise the `CancelledError`, however, it will still
    wait for all tasks to complete.

    See:
    - https://discuss.python.org/t/asyncio-cancel-a-cancellation-utility-as-a-coroutine-this-time-with-feeling/26304
    - https://github.com/python/cpython/issues/103486
    - https://github.com/facebookincubator/later/blob/main/later/task.py
    """
    remaining: set[asyncio.Task] = set()

    # Go through all passed tasks and cancel them if they aren't already done.
    for task in tasks:
        if task is None:
            continue

        if not task.done():
            _ = task.cancel()

        remaining.add(task)

    # Early out: empty list passed or list of just None
    if not remaining:
        return

    if loop is None:
        loop = asyncio.get_running_loop()

    # Now wait for the tasks to actually complete.
    # This is done by adding done callbacks to each task to track their state. Once all are done, the tracking Future is
    # resolved.

    waiter = loop.create_future()
    errs = set()

    def on_done(task: asyncio.Task):
        if waiter.cancelled():
            return

        if not task.cancelled():
            if task.exception():
                errs.add(task.exception())
            else:
                msg = "task completed when expected to cancel"
                errs.add(asyncio.InvalidStateError(msg, task))

        remaining.remove(task)

        if not remaining:
            if errs:
                msg = "cancelled tasks raised unexpected exception"
                waiter.set_exception(ExceptionGroup(msg, list(errs)))
            else:
                waiter.set_result(None)

    for task in remaining:
        task.add_done_callback(on_done)

    # This part handles adhering to asyncio's cancel contract: if this coroutine is cancelled, it will *still* wait
    # for all tasks to complete, however, once it's finished it will re-raise the CancelledError as expected.
    await shield_until_complete(waiter)


async def shield_until_complete(fut: asyncio.Future):
    """Helper that ensures the given future completes *and* adheres to the `.cancel()` contract.

    Like `asyncio.shield`, using `await shield_until_complete(fut)` ensures that the task represented by `fut` runs
    until completion, even if this coroutine is cancelled. However, unlike `asyncio.shield`, if this coroutine is
    cancelled, it'll re-raise the `CancelledError` once the wrapped future is finished.

    This prevents cleanup routines from swallowing cancellation while allowing them to complete.
    """
    cancelled_err = None

    while not fut.done():
        try:
            await asyncio.shield(fut)

        except asyncio.CancelledError as err:
            cancelled_err = err
            continue

    if cancelled_err:
        raise cancelled_err from None

    return fut.result()
