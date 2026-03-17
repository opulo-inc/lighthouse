# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Common bits used by all check submodules."""

from __future__ import annotations

import enum
from collections.abc import AsyncGenerator, Callable
from dataclasses import dataclass, field
from typing import Any, ClassVar

from glimmer.common.event_stream import stream
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.common import datastore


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


@dataclass(frozen=True, kw_only=True, slots=True)
class CheckSavedDetails:
    """Additional details included when a `Check` is saved to the datastore. The datastore event might only include
    the top-level `Preflight` model, so this includes the specific `Check` that was saved, if applicable.

    Note that this isn't emitted by check submodules directly, it's emitted via the hooks in `create_check_store()`.
    """

    check: Check | None = None
    details: Any | None = None


async def check_saved_stream[T: Check, R](
    store: datastore.IDatastore,
    check_type: type[T],
    transformer: Callable[[T], R | None] = (lambda x: x),
) -> AsyncGenerator[R]:
    """A helper for creating a filtered, serializable stream for a specific `Check`. This is used by the RPC controllers
    to provide notifier implementations.
    """
    filtered_transformer: Callable[..., Any | None] = create_filtered_transformer(
        check_type=check_type, next=transformer
    )

    with stream(store.on_saved, transformer=filtered_transformer) as events:
        async for event in events:
            if event is not None:
                yield event


def create_filtered_transformer[T: Check](check_type: type[T], next: Callable[[T], Any]):
    def transformer(event: datastore.SavedEvent):
        if event.value is None:
            return None

        if isinstance(event.value, check_type):
            return next(event.value)

        if isinstance(event.details, CheckSavedDetails) and isinstance(event.details.check, check_type):
            return next(event.details.check)

        return None

    return transformer
