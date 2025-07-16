# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections.abc import Callable
from types import MappingProxyType, UnionType
from typing import Any, Protocol, overload

#
# Missing typedefs, based on typeshed
#


type SingleDispatchCallableRegType = type[Any] | UnionType


class SingleDispatchCallable[T](Protocol):
    registry: MappingProxyType[Any, Callable[..., T]]

    def dispatch(self, cls: Any) -> Callable[..., T]: ...

    @overload
    def register(
        self, cls: SingleDispatchCallableRegType, func: None = None
    ) -> Callable[[Callable[..., T]], Callable[..., T]]: ...
    @overload
    def register(self, cls: Callable[..., T], func: None = None) -> Callable[..., T]: ...
    @overload
    def register(self, cls: SingleDispatchCallableRegType, func: Callable[..., T]) -> Callable[..., T]: ...

    def __call__(self, /, *args: Any, **kwargs: Any) -> T: ...
