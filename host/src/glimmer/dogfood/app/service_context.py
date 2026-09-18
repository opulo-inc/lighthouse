# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

from collections.abc import Callable, Generator
from contextlib import AbstractContextManager, contextmanager

type IServiceContext[T] = Callable[[], AbstractContextManager[T]]


def create_child[P, C](parent: IServiceContext[P], accessor: Callable[[P], C]) -> IServiceContext[C]:
    @contextmanager
    def context() -> Generator[C]:
        with parent() as services:
            yield accessor(services)

    return context


def create_passthrough[S](service: S) -> IServiceContext[S]:
    @contextmanager
    def context() -> Generator[S]:
        yield service

    return context
