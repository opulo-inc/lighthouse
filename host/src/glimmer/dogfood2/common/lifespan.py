# Copyright (c) 2026 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import contextlib
from collections.abc import Generator, Sequence
from dataclasses import dataclass
from typing import Any, Protocol, override, runtime_checkable


@runtime_checkable
class SupportsLifespan[R](Protocol):
    def lifespan(self) -> Generator[R]: ...


class LifespanFunction[R](Protocol):
    def __call__(self) -> Generator[R]: ...


type Lifespan[R] = SupportsLifespan[R] | LifespanFunction[R] | contextlib.AbstractContextManager[R]


@contextlib.contextmanager
def lifespan(*spans: Lifespan[Any]) -> Generator[Sequence[Any]]:
    with contextlib.ExitStack() as stack:
        values = [
            stack.enter_context(
                as_context_manager(span),
            )
            for span in spans
        ]
        yield values


@contextlib.contextmanager
def as_context_manager[R](lifespan: Lifespan[R]) -> Generator[R]:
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
class StartupShutdownLifespan(SupportsLifespan):
    target: SupportsStartupShutdown

    @override
    def lifespan(self):
        self.target.startup()
        try:
            yield self.target
        finally:
            self.target.shutdown()
