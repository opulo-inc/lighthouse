# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Add marks to functions and classes

This is loosely based on `pytest.mark`, though it's much less sophisticated.
"""

from __future__ import annotations

import inspect
from collections.abc import Generator, Iterable, KeysView, Mapping, Sequence
from dataclasses import dataclass, field
from types import FunctionType, MappingProxyType, MethodType
from typing import Any, Final, Protocol, final, overload
from weakref import WeakKeyDictionary

# NOTE: Markables are limited to *real* functions and types. Notably, this means that you can mark a class method
# but not an instance method.
type Markable = FunctionType | type

# Even though instance methods (MethodType) are not *markable*, you can use them to look up associated marks on the
# class method (FunctionType). This union captures that.
type HasMarks = MethodType | Markable


type MarkableSet = KeysView[Markable]
type MarkMap = Mapping[str, Mark]
type MarkArgs = Sequence[Any]
type MarkKwargs = Mapping[str, Any]


def create(name: str) -> MarkDecorator:
    """Creates a named mark decorator."""
    return MarkDecorator(mark=Mark(name=name))


@final
@dataclass(frozen=True, slots=True)
class Mark:
    name: str
    args: MarkArgs = field(default_factory=tuple)
    kwargs: MarkKwargs = field(default_factory=dict)


def has_mark(target: HasMarks, mark: Mark | str) -> bool:
    """Checks if the given target has the given mark.

    NOTE: Only matches mark name, not mark arguments.
    """
    if isinstance(mark, Mark):
        mark = mark.name

    return mark in get_marks(target)


def get_mark(target: HasMarks, name: str) -> Mark | None:
    return get_marks(target).get(name, None)


def get_marks(target: HasMarks) -> MarkMap:
    return _REGISTRY.get_marks(target)


def get_marked_methods(type_: type, name: str) -> Generator[tuple[str, FunctionType, Mark]]:
    for method_name, method in inspect.getmembers(type_, inspect.isfunction):
        mark = get_mark(method, name)
        if not mark:
            continue

        yield method_name, method, mark


def get_targets(mark: Mark | str) -> MarkableSet:
    if isinstance(mark, Mark):
        mark = mark.name
    return _REGISTRY.get_targets(mark)


def clear_marks(target: Markable):
    return _REGISTRY.clear_marks(target)


def clear(mark: Mark | str) -> None:
    return _REGISTRY.clear(mark)


def clear_all() -> None:
    return _REGISTRY.clear_all()


@overload
def add_mark[T: Markable](target: T, mark: str, /, *args, **kwargs) -> T: ...


@overload
def add_mark[T: Markable](target: T, mark: Mark, /) -> T: ...


def add_mark[T: Markable](target: T, mark: str | Mark, /, *args, **kwargs) -> T:
    if isinstance(mark, str):
        mark = Mark(mark, args, kwargs)

    _REGISTRY.add_mark(target, mark)

    return target


class BakedMarkDecorator(Protocol):
    def __call__[T: Markable](self, target: T, /) -> T: ...


@final
@dataclass(frozen=True, slots=True)
class MarkDecorator:
    mark: Mark

    def targets(self) -> MarkableSet:
        return get_targets(self.mark.name)

    def has(self, target: HasMarks) -> bool:
        return has_mark(target, self.mark)

    def get(self, target: HasMarks) -> Mark | None:
        return get_mark(target, self.mark.name)

    def methods(self, type_: type):
        return get_marked_methods(type_, self.mark.name)

    def with_args(self, *args, **kwargs):
        return MarkDecorator(
            mark=Mark(
                self.mark.name,
                args,
                kwargs,
            ),
        )

    @overload
    def __call__[T: Markable](self, __target: T, /) -> T: ...
    @overload
    def __call__(self, __target=None, /, *args, **kwargs) -> BakedMarkDecorator: ...

    def __call__(self, /, *args, **kwargs) -> BakedMarkDecorator | Markable:
        if kwargs or len(args) != 1:
            return self.with_args(*args, **kwargs)

        __target = args[0]

        if not isinstance(__target, type | FunctionType):
            return self.with_args(*args, **kwargs)

        add_mark(
            __target,
            self.mark,
        )
        return __target


@final
@dataclass(slots=True, frozen=True)
class _WeakKeyBiMapMap[K, VK, V]:
    _forward: WeakKeyDictionary[K, dict[VK, V]] = field(init=False, default_factory=WeakKeyDictionary)
    _reverse: dict[VK, WeakKeyDictionary[K, None]] = field(init=False, default_factory=dict)

    def add(self, k: K, vk: VK, v: V):
        v_set = self._forward.setdefault(k, dict())
        v_set[vk] = v

        k_set = self._reverse.setdefault(vk, WeakKeyDictionary())
        k_set[k] = None

    def lookup(self, k: K, default: Mapping[VK, V] | None = None) -> Mapping[VK, V]:
        return MappingProxyType(self._forward.get(k, default=default or {}))

    def remove(self, k: K):
        v_set = self._forward.pop(k, {})
        for vk in v_set:
            if (k_set := self._reverse.get(vk, None)) is not None:
                k_set.pop(k, None)

    def clear(self):
        self._forward.clear()
        self._reverse.clear()

    def reverse(self, vk: VK, default: Iterable[K] | None = None) -> KeysView[K]:
        try:
            return dict.fromkeys(self._reverse[vk]).keys()
        except KeyError:
            return dict.fromkeys(default or []).keys()

    def remove_reverse(self, vk: VK):
        for k in self._reverse.pop(vk, ()):
            self._forward.get(k, {}).pop(vk, None)


@final
@dataclass(slots=True, frozen=True)
class _MarkRegistry:
    _map: _WeakKeyBiMapMap[Markable, str, Mark] = field(init=False, default_factory=_WeakKeyBiMapMap)

    def add_mark(self, target: Markable, mark: Mark):
        target = self._resolve_target(target)
        self._map.add(target, mark.name, mark)

    def get_marks(self, target: HasMarks) -> Mapping[str, Mark]:
        target = self._resolve_target(target)
        return self._map.lookup(target)

    def get_targets(self, mark: str | Mark) -> KeysView[Markable]:
        if isinstance(mark, Mark):
            mark = mark.name

        return self._map.reverse(mark)

    def clear_marks(self, target: Markable):
        self._map.remove(target)

    def clear(self, mark: str | Mark):
        if isinstance(mark, Mark):
            mark = mark.name
        self._map.remove_reverse(mark)

    def clear_all(self):
        self._map.clear()

    def _resolve_target(self, target: HasMarks):
        if inspect.ismethod(target):
            target = target.__func__
        return target


_REGISTRY: Final[_MarkRegistry] = _MarkRegistry()
