# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

from __future__ import annotations

import enum
from collections.abc import Callable, Generator
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass, field
from typing import ClassVar, Final, Protocol, override

from glimmer.common.change_notifier import ChangeNotifier, IListenable
from glimmer.common.statemachine import StateEnum


class Outcome(StateEnum):
    NOT_DONE = enum.auto()
    COMPLETED = enum.auto()
    SKIPPED = enum.auto()


@dataclass(kw_only=True)
class Check:
    NAME: ClassVar[str] = "unset"

    outcome: Outcome = field(init=False, default=Outcome.NOT_DONE)

    @property
    def is_done(self) -> bool:
        return self.outcome != Outcome.NOT_DONE


class IRepository[T](IListenable, Protocol):
    def optional(self) -> T | None: ...
    def get(self) -> T: ...
    def exclusive(self) -> AbstractContextManager[ExclusiveContext[T]]: ...


@dataclass(kw_only=True, slots=True, repr=False)
class ExclusiveContext[V]:
    check: Final[V]
    checkpoint: Final[Callable[[], None]]


@dataclass
class RepositoryStub[T](ChangeNotifier, IRepository):
    value: T

    @override
    def optional(self) -> T | None:
        return self.value

    @override
    def get(self) -> T:
        return self.value

    @override
    @contextmanager
    def exclusive(self) -> Generator[ExclusiveContext[T]]:
        context = ExclusiveContext(
            check=self.value,
            checkpoint=lambda: self.notify_listeners(),
        )
        yield context
        self.notify_listeners()
