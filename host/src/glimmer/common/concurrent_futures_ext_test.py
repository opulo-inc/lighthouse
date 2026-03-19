# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from concurrent.futures import ThreadPoolExecutor

import pytest

from .concurrent_futures_ext import async_shutdown_executor, shutdown_executor

# NOTE: These are very basic tests, see `background` and `scoped_executor` for more thorough tests.


def test_empty():
    with ThreadPoolExecutor(max_workers=1) as executor:
        shutdown_executor(executor, timeout=0.1)


@pytest.mark.asyncio
async def test_empty_async():
    with ThreadPoolExecutor(max_workers=1) as executor:
        await async_shutdown_executor(executor, timeout=0.1)
