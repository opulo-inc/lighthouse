# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Callable
from typing import assert_type

from .events import Emitter


class CallRecorder:
    def __init__(self):
        super().__init__()
        self.calls = list()

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))


def test_emitter():
    emitter = Emitter()
    callback = CallRecorder()

    dispose = emitter.event(callback)

    emitter.fire()
    assert len(callback.calls) == 1

    dispose()
    emitter.fire()
    assert len(callback.calls) == 1


def test_emitter_args():
    emitter = Emitter[int, str]()

    _ = assert_type(emitter.fire, Callable[[int, str], None])

    callback = CallRecorder()
    emitter.event(callback)

    emitter.fire(1, "2")

    assert callback.calls[0] == ((1, "2"), {})


def test_add_listener_during_callback():
    emitter = Emitter()

    callback2 = CallRecorder()

    def callback():
        emitter.event(callback2)

    emitter.event(callback)

    emitter.fire()

    assert len(callback2.calls) == 0, "adding a listener in a callback should not be run until the next fire()"

    emitter.fire()

    assert len(callback2.calls) == 1, "added listener should get called during the next fire()"


def test_remove_listener_during_callback():
    emitter = Emitter()

    callback2 = CallRecorder()

    def callback():
        emitter.remove_listener(callback2)

    emitter.event(callback)
    emitter.event(callback2)

    emitter.fire()

    assert len(callback2.calls) == 1, "a listener removed during a callback will still receive the event"

    emitter.fire()

    assert len(callback2.calls) == 1, "the removed listener will not receive subsequent events"
