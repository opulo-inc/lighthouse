# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import contextlib
from collections.abc import Callable, Generator
from dataclasses import dataclass, field
from typing import Any, Protocol, override, runtime_checkable


@runtime_checkable
class SupportsLifespan[R](Protocol):
    def lifespan(self) -> Generator[R]: ...


class LifespanFunction[R](Protocol):
    def __call__(self) -> Generator[R]: ...


type Lifespan[R] = SupportsLifespan[R] | LifespanFunction[R] | contextlib.AbstractContextManager[R]


@contextlib.contextmanager
def enter(*spans: Lifespan[Any]) -> Generator[Stack]:
    with Stack() as stack:
        for span in spans:
            stack.enter(_as_contextmanager(span))
        yield stack


type ExitCallback = Callable[[], None]


@dataclass
class Stack:
    """A modified version of `contextlib.ExitStack` with specific behavior changes:

    - It does not propagate exception context during `__exit__`.
    - It does not allow `__exit__` to suppress exceptions.
    - It collects all exceptions during exit into an `ExceptionGroup`.

    See:
    - https://github.com/python/cpython/issues/102201
    - https://discuss.python.org/t/raising-exceptiongroup-when-leaving-exitstack-in-case-of-exceptions-in-callbacks/56154/10
    """

    _exit_callbacks: list[ExitCallback] = field(init=False, repr=False, default_factory=list)

    def enter[R = Any](self, span: Lifespan[R]) -> R:
        cm = _as_contextmanager(span)

        result = cm.__enter__()

        def exit_wrapper():
            cm.__exit__(None, None, None)

        self._exit_callbacks.append(exit_wrapper)
        return result

    def __enter__(self) -> Stack:
        return self

    def __exit__(self, exc_type, exc_value, traceback):
        exceptions = []

        if exc_value:
            exceptions.append(exc_value)

        for cb in reversed(self._exit_callbacks):
            try:
                cb()
            except Exception as e:  # noqa: BLE001
                exceptions.append(e)

        self._exit_callbacks.clear()

        if exceptions:
            msg = "Lifespan stack exited with exceptions"
            raise BaseExceptionGroup(msg, exceptions) from None


@contextlib.contextmanager
def _as_contextmanager[R](lifespan: Lifespan[R]) -> Generator[R]:
    match lifespan:
        case contextlib.AbstractContextManager():
            with lifespan as value:
                yield value
            return
        case SupportsLifespan():
            fn = lifespan.lifespan
        case _:
            fn = lifespan

    with contextlib.contextmanager(fn)() as value:
        yield value


class SupportsStartupShutdown(Protocol):
    def startup(self): ...
    def shutdown(self): ...


# Simple wrapper over services like `machineio` and `cameraio` that don't use `lifespan` but instead use startup/shutdown.
@dataclass(slots=True, frozen=True, repr=False)
class StartupShutdown(SupportsLifespan):
    target: SupportsStartupShutdown

    @override
    def lifespan(self):
        self.target.startup()
        try:
            yield self.target
        finally:
            self.target.shutdown()
