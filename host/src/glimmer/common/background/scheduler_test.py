# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from unittest.mock import Mock

import pytest

from glimmer.common import lifespan

from .exceptions import InvalidStateError
from .scheduler import Scheduler


@pytest.mark.asyncio
async def test_basics():

    scheduler = Scheduler()

    with pytest.raises(InvalidStateError, match="before startup"):
        scheduler.spawn(lambda: None)

    with lifespan.enter(scheduler):
        job = scheduler.spawn(lambda: 1 + 1)

        result = await job
        assert result == 2

        assert scheduler.pending_count == 0

    with pytest.raises(InvalidStateError, match="closed scheduler"):
        scheduler.spawn(lambda: None)


def test_exception_handler():
    exception_handler = Mock()

    scheduler = Scheduler(exception_handler=exception_handler)

    def taskfn():
        raise ValueError("oops")

    with lifespan.enter(scheduler):
        job = scheduler.spawn(taskfn)

    with pytest.raises(ValueError, match="oops"):
        job.wait(timeout=1)

    assert scheduler.pending_count == 0
    assert exception_handler.call_count == 1
    context = exception_handler.call_args.args[0]
    assert context.scheduler is scheduler
    assert context.job.func is taskfn
    assert isinstance(context.exception, ValueError)
    assert str(context.exception) == "oops"
