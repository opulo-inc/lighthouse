# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import functools
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any, Protocol, cast, get_protocol_members, is_protocol, override


class ProcotolProxy:
    """A proxy class that allows hooking into attribute and method access on a target object, crafted specifically to
    use with Protocol (interface) types, providing a semblance of type safety.

    NOTE: This intentionally *only* forwards attributes and methods that are defined in the protocol!

    TODO: This does not pass `isinstance` checks, maybe implement __subclass_hook__ / call register?

    References:
    - https://github.com/GrahamDumpleton/wrapt/blob/develop/src/wrapt/wrappers.py
    - https://docs.python.org/3/reference/datamodel.html#special-lookup
    """

    @classmethod
    def create[T](cls, target_type: type[T], target: T, handler: Handler) -> T:
        return cast(T, cls(target_type, target, handler))

    def __init__[T](self, target_type: type[T], target: T, handler: Handler):
        super().__init__()

        target_protocol = _find_first_protocol_base(target_type)

        object.__setattr__(self, "__proxied_members__", get_protocol_members(target_protocol))
        object.__setattr__(self, "__proxy_handler__", handler)
        object.__setattr__(self, "__target__", target)

    def __getattr__(self, name: str):
        target = self.__target__
        if name not in self.__proxied_members__:
            return getattr(target, name)
        return self.__proxy_handler__.get(target, name)

    @override
    def __setattr__(self, name: str, value: Any):
        target = self.__target__
        if name not in self.__proxied_members__:
            return setattr(target, name, value)
        return self.__proxy_handler__.set(target, name, value)

    @override
    def __delattr__(self, name: str):
        target = self.__target__
        if name not in self.__proxied_members__:
            return delattr(target, name)
        return self.__proxy_handler__.delete(target, name)


class Handler[T](Protocol):
    """The handler contains traps for getting, setting, and deleting attributes on the target object."""

    def get(self, instance: T, name: str) -> Any:
        return getattr(instance, name)

    def set(self, instance: T, name: str, value: Any) -> None:
        setattr(instance, name, value)

    def delete(self, instance: T, name: str) -> None:
        delattr(instance, name)


@dataclass
class MethodHandler[T](Handler[T]):
    """A handler adds traps for method invocation."""

    _wrappers: dict[str, Callable] = field(default_factory=dict, repr=False, init=False)

    @override
    def get(self, instance: T, name: str):
        member = super().get(instance, name)

        if name in self._wrappers:
            return self._wrappers[name]

        if not callable(member):
            return member

        @functools.wraps(member)
        def wrapper(*args, **kwargs):
            return self.method(instance, name, member, args, kwargs)

        self._wrappers[name] = wrapper

        return wrapper

    def method(self, instance: T, name: str, target_method: Callable, args: tuple[Any], kwargs: dict[str, Any]) -> Any:
        return target_method(*args, **kwargs)


@dataclass
class CallbackMethodHandler[T](MethodHandler[T]):
    """A simple `MethodHandler` that invokes a callback for method calls, saving you a subclass if all you need is a callback."""

    callback: CallbackMethodHandlerCallback[T] = field(repr=False)

    @override
    def method(self, instance: T, name: str, target_method: Callable, args: tuple[Any], kwargs: dict[str, Any]) -> Any:
        return self.callback(instance, name, target_method, args, kwargs)


class CallbackMethodHandlerCallback[T](Protocol):
    def __call__(
        self, instance: T, name: str, target_method: Callable, args: tuple[Any], kwargs: dict[str, Any]
    ) -> Any:
        """Callback for method calls, used by `CallbackMethodHandler`."""


def _find_first_protocol_base(cls: type) -> type:
    """Find the first base class that is a protocol."""
    for base in cls.__mro__:
        if is_protocol(base):
            return base
    msg = f"no protocol base found for {cls.__name__}, tried {cls.__mro__}"
    raise TypeError(msg)
