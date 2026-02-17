# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

import pytest

from .event_stream import stream, stream_many
from .events import Event


@pytest.mark.asyncio
async def test_stream():
    event = Event[int]()

    with stream(event) as events:
        event.emit(1)
        event.emit(2)
        event.emit(3)

        assert await anext(events) == 1
        assert await anext(events) == 2
        assert await anext(events) == 3

    assert events.is_closed, "stream should be closed after exiting context"
    assert not event.has_listeners, "stream should have unsubscribed from event after exiting context"


@pytest.mark.asyncio
async def test_stream_err():
    event = Event[int]()
    events = None

    with pytest.raises(ValueError, match="test error"):  # noqa: PT012, SIM117
        with stream(event) as events:
            event.emit(1)
            raise ValueError("test error")

    assert events is not None
    assert events.is_closed, "stream should be closed after exiting context, even on error"
    assert not event.has_listeners, "stream should have unsubscribed from event after exiting context, even on error"


@pytest.mark.asyncio
async def test_close_stream():
    event = Event[int]()

    with stream(event) as events:
        event.emit(1)
        events.close()  # manually close the stream

        assert events.is_closed, "stream should be closed after calling close()"
        assert not event.has_listeners, "stream should have unsubscribed from event after close"

        # emitting more events should not cause errors, but should be dropped
        event.emit(2)

        with pytest.raises(StopAsyncIteration):
            await anext(events)


@pytest.mark.asyncio
async def test_stream_many():
    event1 = Event[int]()
    event2 = Event[str]()

    with stream_many(event1, event2) as events:
        event1.emit(1)
        event2.emit("hello")
        event1.emit(2)
        event2.emit("world")

        assert await anext(events) == 1
        assert await anext(events) == "hello"
        assert await anext(events) == 2
        assert await anext(events) == "world"

    assert not event1.has_listeners, "stream should have unsubscribed from events"
    assert not event2.has_listeners, "stream should have unsubscribed from events"
