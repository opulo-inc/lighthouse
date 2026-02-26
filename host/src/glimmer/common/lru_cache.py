# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import threading
from collections import OrderedDict
from collections.abc import Hashable
from dataclasses import dataclass, field
from typing import Any, Final


@dataclass(slots=True, frozen=True, kw_only=True)
class Statistics:
    hits: int = 0
    misses: int = 0
    evictions: int = 0
    size: int = 0
    maxsize: int = 0


@dataclass(slots=True, kw_only=True)
class LRUCache:
    """A simple, thread-safe LRU cache.

    This is useful in cases where `functools.lru_cache` is not suitable, such as when we want to share a cache across
    multiple methods or avoid using the decorator syntax.

    Note:
    - It does *not* hold strong references to cache keys, avoiding unnecessary accumulation of memory when "large" keys
      are used. It does this by hashing keys before inserting them into the cache.
    - Because of the above, it is not possible to retrieve the original key from the cache and there is no way to
      iterate over the cache keys.
    - It uses a single, non-reentrant lock to ensure thread safety. Because of this, all operations should be
      considered atomic.
    - Because all operations must be atomic, there is no `has()` method to check for the presence of a key without
      retrieving it. This is because it's possible to another thread to cause the key to be evicted in the time between
      `has()` and `get()`. Instead, you can use `get()` and catch the `KeyError` if the key is not present.
    - Likewise, there's no `get_or_set(key, factory)` method, as factory could itself try to access the cache, leading
      to a deadlock.
    """

    maxsize: Final[int]

    _cache: Final[OrderedDict[int, Any]] = field(default_factory=OrderedDict, init=False, repr=False)
    _lock: Final[threading.Lock] = field(default_factory=threading.Lock, init=False, repr=False)

    _hits: int = field(default=0, init=False, repr=False)
    _misses: int = field(default=0, init=False, repr=False)
    _evictions: int = field(default=0, init=False, repr=False)

    @property
    def statistics(self) -> Statistics:
        return Statistics(
            hits=self._hits,
            misses=self._misses,
            evictions=self._evictions,
            size=len(self._cache),
            maxsize=self.maxsize,
        )

    def clear(self) -> None:
        with self._lock:
            self._cache.clear()

    def set(self, key: Hashable, value: Any) -> None:
        key_ = hash(key)

        with self._lock:
            if key_ in self._cache:
                self._cache.move_to_end(key_)

            self._cache[key_] = value

            if len(self._cache) > self.maxsize:
                self._cache.popitem(last=False)
                self._evictions += 1

    def get(self, key: Hashable) -> Any:
        """Get a value from the cache. Raises `KeyError` if the key is not present."""
        _key = hash(key)

        with self._lock:
            if _key in self._cache:
                self._hits += 1
                self._cache.move_to_end(_key)
                return self._cache[_key]

            self._misses += 1
            raise KeyError(key)

    def drop(self, key: Hashable) -> None:
        _key = hash(key)
        with self._lock:
            self._cache.pop(_key, None)
