# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import enum
import threading
from typing import Any

# Similar to mo-threads Signal
# https://github.com/klahnakoski/mo-threads/blob/dev/mo_threads/signals.py


class PromiseState(enum.Enum):
    PENDING = 0
    FULFILLED = 1
    REJECTED = 2


class Promise:
    _state: PromiseState = PromiseState.PENDING
    _value: Any
    _settled_event: threading.Event

    def __init__(self):
        self._settled_event = threading.Event()

    @property
    def settled(self) -> bool:
        return self.rejected or self.fulfilled

    @property
    def rejected(self) -> bool:
        return self._state == PromiseState.REJECTED

    @property
    def fulfilled(self) -> bool:
        return self._state == PromiseState.FULFILLED

    def resolve(self, value: Any):
        self._value = value
        self._state = PromiseState.FULFILLED
        self._settled_event.set()

    def reject(self, value: Any):
        self._value = value
        self._state = PromiseState.REJECTED
        self._settled_event.set()

    def result(self, timeout: float | None = None):
        settled = self._settled_event.wait(timeout=timeout)

        if not settled:
            raise TimeoutError()

        if self.fulfilled:
            return self._value

        raise self._value
