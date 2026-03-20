# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Common bits used by all check submodules."""

from __future__ import annotations

import enum
from collections.abc import Callable
from contextlib import suppress
from dataclasses import dataclass, field
from typing import Any, ClassVar

from glimmer.common.events import RemoveListener
from glimmer.common.statemachine import StateEnum
from glimmer.dogfood.common import datastore
from glimmer.dogfood.common.rpc import Notify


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


def check_saved_notifier[T: Check, R](
    notify: Notify,
    store: datastore.IDatastore,
    check_type: type[T],
    to_schema: Callable[[T], R | None] = (lambda x: x),
) -> RemoveListener:
    def convert_and_notify(value):
        if value is None:
            return
        notify(to_schema(value))

    with suppress(datastore.DoesNotExistError), store.reader() as r:
        convert_and_notify(r.get(check_type))

    def handle_saved(event: datastore.SavedEvent):
        if isinstance(event.value, check_type):
            convert_and_notify(event.value)
            return

        if isinstance(event.details, CheckSavedDetails) and isinstance(event.details.check, check_type):
            convert_and_notify(event.details.check)
            return

    return store.on_saved(handle_saved)
