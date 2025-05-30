# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from collections.abc import Callable
from typing import overload

import pydantic

from .events import Emitter, Event
from .pydantic_ext import model_replace

type Getter[T] = Callable[[], T]
type Setter[T] = Callable[[T], None]
type Updater[T] = Callable[..., T]


class SimpleObservableState[T: pydantic.BaseModel]:
    """A basic helper for observing changes to an instance of a Pydantic Model."""

    __slots__ = (
        "_emitter",
        "_value",
    )

    _value: T
    _emitter: Emitter[T]

    @classmethod
    def create[S: pydantic.BaseModel](cls, default: S) -> tuple[Getter[S], Setter[S], Updater[S], Event[S]]:
        """Convenience constructor that returns a tuple with the getter, setter, updater, and event.

        Example:

        ```python
        def __init__(self):
            self.state, self._set_state, self._update_state, self.on_state_changed = SimpleObservableState.create(ExampleModel())
        ```
        """
        instance = SimpleObservableState[S](default)
        return instance.get, instance.set, instance.update, instance.on_changed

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

    @overload
    def update(self, /, **kwargs) -> T: ...
    @overload
    def update(self, _partial: T, /) -> T: ...
    def update(self, _partial: T | None = None, /, **kwargs) -> T:
        if _partial is not None:
            self._value = model_replace(self._value, _partial, **kwargs)
        else:
            self._value = model_replace(self._value, **kwargs)

        self.notify_changed()
        return self._value
