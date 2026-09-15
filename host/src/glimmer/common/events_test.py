# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Callable
from typing import assert_type

import pytest

from .events import Emitter


class CallRecorder:
    def __init__(self):
        super().__init__()
        self.calls = list()

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))


def test_event():
    event = Emitter()
    callback = CallRecorder()

    dispose = event(callback)

    event.emit()
    assert len(callback.calls) == 1

    dispose()
    event.emit()
    assert len(callback.calls) == 1


def test_event_with_args():
    event = Emitter[int, str]()

    _ = assert_type(event.emit, Callable[[int, str], None])

    callback = CallRecorder()
    event(callback)

    event.emit(1, "2")

    assert callback.calls[0] == ((1, "2"), {})


def test_remove_listener_context():
    event = Emitter()
    callback = CallRecorder()

    with event(callback):
        event.emit()

    event.emit()

    assert len(callback.calls) == 1, "listener should only be called once since it was removed after the context exited"


def test_remove_listener_context_exception():
    event = Emitter()
    callback = CallRecorder()

    with pytest.raises(ValueError, match="test exception"):  # noqa: PT012, SIM117
        with event(callback):
            event.emit()
            raise ValueError("test exception")

    event.emit()

    assert len(callback.calls) == 1, "listener should still be removed even if an exception is raised in the context"


def test_add_listener_during_callback():
    event = Emitter()

    callback2 = CallRecorder()

    def callback():
        event(callback2)

    event(callback)

    event.emit()

    assert len(callback2.calls) == 0, "adding a listener in a callback should not be run until the next fire()"

    event.emit()

    assert len(callback2.calls) == 1, "added listener should get called during the next fire()"


def test_remove_listener_during_callback():
    event = Emitter()

    callback2 = CallRecorder()

    def callback():
        event.remove_listener(callback2)

    event(callback)
    event(callback2)

    event.emit()

    assert len(callback2.calls) == 1, "a listener removed during a callback will still receive the event"

    event.emit()

    assert len(callback2.calls) == 1, "the removed listener will not receive subsequent events"
