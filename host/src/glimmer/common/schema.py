# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import functools
from collections.abc import Callable
from contextlib import suppress
from typing import Any, cast
from weakref import WeakKeyDictionary

from loglady import CapturedException
from pydantic import BaseModel

from glimmer.common.lru_cache import LRUCache


class Schema(
    BaseModel,
    extra="allow",
    frozen=True,
    use_attribute_docstrings=True,
):
    """Base model for "schema"s - explicitly typed data transfer objects"""

    pass


type _ExceptionCache = WeakKeyDictionary[BaseException, CapturedException]
_exception_cache: _ExceptionCache | None = None
_schema_cache: LRUCache | None = None


def enable_cache(size: int = 512):
    global _schema_cache, _exception_cache  # noqa: PLW0603

    if size <= 0:
        disable_cache()
        return

    _schema_cache = LRUCache(maxsize=size)
    _exception_cache = WeakKeyDictionary()


def disable_cache():
    global _schema_cache, _exception_cache  # noqa: PLW0603

    if _schema_cache is not None:
        _schema_cache.clear()
    _schema_cache = None

    if _exception_cache is not None:
        _exception_cache.clear()
    _exception_cache = None


def cache_statistics():
    return _schema_cache.statistics if _schema_cache is not None else None


def _convert_cached(schema: type, value: Any, converter: Callable[[Any], Any]) -> Any:
    if _schema_cache is None:
        return converter(value)

    key = (schema, hash(value))

    with suppress(KeyError):
        return _schema_cache.get(key)

    value = converter(value)

    _schema_cache.set(key, value)

    return value


def cached_converter[F: Callable[[type, Any], Schema]](to_schema: F) -> F:
    """Decorator for class methods or free functions caches expensive model-to-schema conversions

    A shared LRU pool is used to avoid having separate pools for every type, which cause unnecessarily holding on to
    unused data and fine-tuning of individual caches for each converter.

    NOTE: They cache key is based on both the destination schema class and the value, since the same value may be
          converted to different schemas. However, if a single class has multiple `to_schema` methods, they will share
          the same cache, which could lead to unexpected results!
    NOTE: The value must be hashable. This would be enforced with a type constraint, but it doesn't work for unions of
          hashable types.
    """

    if isinstance(to_schema, classmethod):
        msg = "@cached_converter must be applied before @classmethod"
        raise TypeError(msg)

    @functools.wraps(to_schema)
    def wrapper(cls: type, value: Any) -> Schema:
        return _convert_cached(cls, value, lambda v: to_schema(cls, v))

    return cast(F, wrapper)


def exception_to_schema(exc: BaseException | None, stack_limit: int = 5) -> CapturedException | None:
    """Convert an exception to a schema for serialization, caching as needed."""
    # NOTE: If different stack_limit values are passed for the same exception, an existing cached value will be
    # returned, which may have a different stack limit. It's not worth try to account for it.
    if exc is None:
        return None

    if _exception_cache is None:
        return CapturedException.create(exc, stack_limit=stack_limit)

    # NOTE: Not all exceptions are hashable, so we use a weak key dictionary to cache them, which allows us to use the
    # exception objects themselves as keys without preventing their garbage collection.

    if exc in _exception_cache:
        return _exception_cache[exc]

    converted = CapturedException.create(exc, stack_limit=stack_limit)

    # TODO: Since WeakKeyDictionary isn't size-limited, it's possible to end up caching a large number of exceptions.
    # However, since items are removed when garbage collected there shouldn't be more items cached than the number of
    # live exceptions. However, there are situations where this could be problematic. It's perhaps worth seeing if
    # LRUCache could be adapted to use WeakRefs.

    try:  # noqa: SIM105 - avoid the overhead of using a context manager here.
        _exception_cache[exc] = converted
    except TypeError:
        # The exception cannot be cached safely, so we just return the converted value without caching.
        pass

    return converted
