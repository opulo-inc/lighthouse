# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import asyncio

import pytest

from .itertools_ext import amerge


def create_iter(name, count):
    async def _iter():
        for i in range(count):
            # NOTE: Can not be zero, otherwise, order is not preserved.
            await asyncio.sleep(0.001)
            yield (name, i)

    return _iter()


@pytest.mark.asyncio
async def test_amerge():
    gen1 = create_iter("a", 3)
    gen2 = create_iter("b", 4)

    merged = amerge(gen1, gen2)

    results = [i async for i in merged]

    assert results == [
        ("a", 0),
        ("b", 0),
        ("a", 1),
        ("b", 1),
        ("a", 2),
        ("b", 2),
        ("b", 3),
    ]


@pytest.mark.asyncio
async def test_amerge_err():
    gen1 = create_iter("a", 3)

    async def gen2():
        async for item in create_iter("b", 1):
            yield item
        raise ValueError("test error")

    gen2_iter = gen2()
    merged = amerge(gen1, gen2_iter)

    with pytest.RaisesGroup(ValueError):
        _ = [i async for i in merged]

    # Should close the other iterators, if even they weren't finished.
    with pytest.raises(StopAsyncIteration):
        await anext(gen1)
