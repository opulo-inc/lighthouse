# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import itertools
from collections.abc import Callable, Iterable, Sequence
from dataclasses import InitVar, dataclass, field
from typing import Any, Protocol, cast

from glimmer.common import logging
from glimmer.common.change_notifier import IListenable


class HasStateProperty[T](IListenable, Protocol):
    @property
    def state(self) -> T: ...


class HasStateMethod[T](IListenable, Protocol):
    def state(self) -> T: ...


type HasState[T] = HasStateProperty[T] | HasStateMethod[T]


type AttributeNameOrGetter[T] = str | Callable[[T], Any]


@dataclass(frozen=True, slots=True)
class StateRecorder[T]:
    target: HasState[T]
    start_disabled: InitVar[bool] = False

    history: list[T] = field(init=False, default_factory=list)

    def __post_init__(self, start_disabled: bool):
        if not start_disabled:
            self.enable()

    def enable(self, *, capture: bool = True):
        self.target.remove_listener(self.capture)
        self.target.add_listener(self.capture)

        if capture:
            self.capture()

    def disable(self):
        self.target.remove_listener(self.capture)

    def capture(self):
        logging.info("captured state")
        self.history.append(self.state)

    def reset(self):
        self.history.clear()

    @property
    def state(self) -> T:
        state = self.target.state
        if callable(state):
            state = cast(T, state())
        return state

    @property
    def latest(self) -> T:
        if not self.history:
            return self.state
        return self.history[-1]

    def __len__(self) -> int:
        return len(self.history)

    def history_of[V](self, key: AttributeNameOrGetter[T]) -> Sequence[V]:  # pyright: ignore[reportInvalidTypeVarUse]
        return tuple(_get(state, key) for state in self.history)

    def unique_history_of[V](self, key: AttributeNameOrGetter[T]) -> Sequence[V]:  # pyright: ignore[reportInvalidTypeVarUse]
        unfiltered = self.history_of(key)
        return tuple(k for k, _ in itertools.groupby(unfiltered))

    def unique_timeline_of(self, key: AttributeNameOrGetter[T]) -> Iterable[T]:
        last_value = object()
        for state in self.history:
            current_value = _get(state, key)
            if current_value is not last_value:
                yield state
            last_value = current_value

    def first_where[V](self, key: AttributeNameOrGetter[T], expected: V | Callable[[V, T], bool]) -> T | None:
        if not callable(expected):
            expected_fn = lambda actual, _: actual == expected  # noqa: E731
        else:
            expected_fn = expected

        for state in self.history:
            actual = _get(state, key)
            if expected_fn(actual, state):
                return state

        return None


def _get[T, V = Any](obj: T, getter: AttributeNameOrGetter[T]) -> V:
    if isinstance(getter, str):
        return getattr(obj, getter)
    return getter(obj)
