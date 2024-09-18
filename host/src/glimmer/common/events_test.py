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
