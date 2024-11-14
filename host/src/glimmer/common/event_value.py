# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from .events import Emitter, Event


class EventValue[T]:
    """A small helper class that combines a value with an event. Whenever `set()` is called to update the value, the
    `on_changed` event is fired."""

    __slots__ = (
        "_value",
        "_emitter",
    )

    _value: T
    _emitter: Emitter[T]

    def __init__(self, default: T):
        super().__init__()
        self._value = default
        self._emitter = Emitter()

    @property
    def on_changed(self) -> Event[T]:
        return self._emitter.event

    def notify_changed(self):
        self._emitter.fire(self._value)

    def get(self) -> T:
        return self._value

    def set(self, value: T) -> None:
        self._value = value
        self.notify_changed()
