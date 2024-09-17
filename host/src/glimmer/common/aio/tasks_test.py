# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import asyncio

import pytest

from .tasks import cancel_and_wait, shield_until_complete


class TestShieldUntilComplete:
    @pytest.mark.asyncio
    async def test_regular_run(self):
        started = asyncio.Event()
        can_finish = asyncio.Event()

        async def task_fn():
            started.set()
            _ = await can_finish.wait()
            return 42

        t = asyncio.create_task(task_fn())
        shielded = asyncio.create_task(shield_until_complete(t))

        _ = await started.wait()

        assert not t.done()
        can_finish.set()

        assert await shielded == 42

    @pytest.mark.asyncio
    async def test_cancel(self):
        started = asyncio.Event()
        can_finish = asyncio.Event()

        async def task_fn():
            started.set()
            _ = await can_finish.wait()
            return 42

        t = asyncio.create_task(task_fn())
        shielded = asyncio.create_task(shield_until_complete(t))

        _ = await started.wait()
        assert not t.done()

        assert shielded.cancel()

        can_finish.set()

        with pytest.raises(asyncio.CancelledError):
            await shielded

        assert not t.cancelled()
        assert t.result() == 42


class TestCancelAndWait:
    @pytest.mark.asyncio
    async def test_simple(self):
        t = asyncio.create_task(asyncio.sleep(1000))

        await cancel_and_wait(t)

        assert t.done()
        assert t.cancelled()

    @pytest.mark.asyncio
    async def test_other_exception(self):
        started = asyncio.Event()

        async def task_fn():
            started.set()
            try:
                await asyncio.sleep(1000)
            except asyncio.CancelledError:
                raise ValueError() from None

        t = asyncio.create_task(task_fn())
        _ = await started.wait()

        with pytest.raises(ExceptionGroup, match="cancel") as ctx:
            await cancel_and_wait(t)

        assert ctx.group_contains(ValueError)

        assert t.done()
        assert t.exception()

    @pytest.mark.asyncio
    async def test_completion(self):
        started = asyncio.Event()

        async def task_fn():
            started.set()
            try:
                await asyncio.sleep(1000)
            except asyncio.CancelledError:
                return 42

        t = asyncio.create_task(task_fn())
        _ = await started.wait()

        with pytest.raises(ExceptionGroup) as ctx:
            await cancel_and_wait(t)

        assert ctx.group_contains(asyncio.InvalidStateError)

        assert t.done()
        assert not t.cancelled()
        assert t.result() == 42

    @pytest.mark.asyncio
    async def test_outer_cancel(self):
        inner_task_started = asyncio.Event()
        inner_task_cancelled = asyncio.Event()
        inner_task_finished = asyncio.Event()

        async def task_fn():
            inner_task_started.set()
            try:
                await asyncio.sleep(1000)
            except asyncio.CancelledError:
                inner_task_cancelled.set()
                await asyncio.sleep(0)
                inner_task_finished.set()
                raise

        inner_task = asyncio.create_task(task_fn())
        _ = await inner_task_started.wait()

        cancel_task = asyncio.create_task(cancel_and_wait(inner_task))

        _ = await inner_task_cancelled.wait()
        assert not cancel_task.done()

        assert cancel_task.cancel()

        with pytest.raises(asyncio.CancelledError):
            await cancel_task

        assert inner_task.done()
        assert inner_task_finished.is_set()
