# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import pytest

from .event_stream import AsyncEventStream
from .events import Event


@pytest.mark.asyncio
async def test_stream():
    event = Event[int]()

    with AsyncEventStream(event) as stream:
        event.emit(1)
        event.emit(2)
        event.emit(3)

        assert await anext(stream) == 1
        assert await anext(stream) == 2
        assert await anext(stream) == 3

    assert stream.is_closed, "stream should be closed after exiting context"
    assert not event.has_listeners, "stream should have unsubscribed from event after exiting context"


@pytest.mark.asyncio
async def test_stream_err():
    event = Event[int]()
    stream = None

    with pytest.raises(ValueError, match="test error"):  # noqa: PT012, SIM117
        with AsyncEventStream(event) as stream:
            event.emit(1)
            raise ValueError("test error")

    assert stream is not None
    assert stream.is_closed, "stream should be closed after exiting context, even on error"
    assert not event.has_listeners, "stream should have unsubscribed from event after exiting context, even on error"


@pytest.mark.asyncio
async def test_close_stream():
    event = Event[int]()

    with AsyncEventStream(event) as stream:
        event.emit(1)
        stream.close()  # manually close the stream

        assert stream.is_closed, "stream should be closed after calling close()"
        assert not event.has_listeners, "stream should have unsubscribed from event after close"

        # emitting more events should not cause errors, but should be dropped
        event.emit(2)

        with pytest.raises(StopAsyncIteration):
            await anext(stream)
