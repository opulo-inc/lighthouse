# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import functools
from collections.abc import Callable
from contextlib import suppress
from typing import Any, cast

from loglady import CapturedException
from pydantic import BaseModel

from glimmer.common.lru_cache import LRUCache


class Schema(
    BaseModel,
    extra="allow",
    frozen=True,
):
    """Base model for "schema"s - explicitly typed data transfer objects"""

    pass


_SCHEMA_CACHE: LRUCache = LRUCache(maxsize=512)


def _convert_cached(schema: type, value: Any, converter: Callable[[Any], Any]) -> Any:
    key = (schema, id(value))

    with suppress(KeyError):
        return _SCHEMA_CACHE.get(key)

    value = converter(value)

    _SCHEMA_CACHE.set(key, value)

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
    NOTE: Instead of computing the true hash of the given value, it just uses `id(value)`. This avoids computing
          expensive hashes for large values, and is sufficient for caching purposes.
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

    return _convert_cached(
        CapturedException,
        exc,
        lambda e: CapturedException.create(e, stack_limit=stack_limit),
    )
