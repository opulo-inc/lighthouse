# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import pytest

from .lru_cache import LRUCache, Statistics


def test_basics():
    cache = LRUCache(maxsize=2)

    assert cache.statistics == Statistics(hits=0, misses=0, size=0, maxsize=2)

    cache.set("a", 1)
    cache.set("b", 2)

    assert cache.get("a") == 1
    assert cache.get("b") == 2

    with pytest.raises(KeyError):
        cache.get("c")

    assert cache.statistics == Statistics(hits=2, misses=1, size=2, maxsize=2)

    cache.set("c", 3)

    with pytest.raises(KeyError):
        assert cache.get("a") is None

    assert cache.get("b") == 2
    assert cache.get("c") == 3

    assert cache.statistics == Statistics(hits=4, misses=2, size=2, maxsize=2, evictions=1)


def test_lru_behavior():
    cache = LRUCache(maxsize=2)

    cache.set("a", 1)
    cache.set("b", 2)

    # Access "a" to make it recently used
    assert cache.get("a") == 1

    # Add "c", which should evict "b" since it's the least recently used
    cache.set("c", 3)

    assert cache.get("a") == 1

    with pytest.raises(KeyError):
        assert cache.get("b") is None

    assert cache.get("c") == 3

    assert cache.statistics == Statistics(hits=3, misses=1, size=2, maxsize=2, evictions=1)


def test_drop_and_clear():
    cache = LRUCache(maxsize=2)

    cache.set("a", 1)
    cache.set("b", 2)

    cache.drop("a")

    with pytest.raises(KeyError):
        assert cache.get("a") is None

    assert cache.get("b") == 2

    cache.clear()

    with pytest.raises(KeyError):
        assert cache.get("b") is None

    assert cache.statistics.size == 0
