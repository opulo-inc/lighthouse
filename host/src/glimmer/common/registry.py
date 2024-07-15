# Copyright (c) 2023 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


"""Very simple registry that can be used for inversion of control / service locator
/ dependency injection stuff

Loosely inspired by [svcs], [wired], and [loglady]

[svcs]: https://svcs.hynek.me/
[wired]: https://wired.readthedocs.io/
[loglady]: https://github.com/theacodes/loglady
"""

from collections.abc import Callable, Hashable
from typing import Any, overload


class Registry:
    def __init__(self):
        super().__init__()
        self._values: dict[Hashable, Any] = {}
        self._factories: dict[Hashable, Callable[[], Any]] = {}

    def register_value(self, key: Hashable, value: Any):
        self._values[key] = value

    def register_factory(self, key: Hashable, factory: Callable[[], Any]):
        self._values[key] = factory

    @overload
    def get[T](self, key: type[T]) -> T: ...

    @overload
    def get(self, key: Hashable) -> Any: ...

    def get(self, key):
        value = self._values.get(key, None)
        if value is not None:
            return value

        factory = self._factories.get(key, None)

        if factory is None:
            msg = f"Nothing registered for {key}"
            raise RuntimeError(msg)

        return factory()

    def __contains__(self, key):
        return key in self._values or key in self._factories
