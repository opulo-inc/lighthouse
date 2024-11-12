# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
from typing import NoReturn

from .types import AsyncFunction


async def periodic[**P, R](
    interval: float, callback: AsyncFunction[P, R], *args: P.args, **kwargs: P.kwargs
) -> NoReturn:
    """Calls a coroutine periodically.

    Note: this does *not* account for the time it takes to run the coroutine,
    so it will not be called exactly every `interval` seconds.
    """
    while True:
        await asyncio.sleep(interval)
        await callback(*args, **kwargs)
