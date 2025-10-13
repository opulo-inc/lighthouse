# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


from __future__ import annotations

from collections import defaultdict
from collections.abc import Callable, Generator
from contextlib import suppress
from dataclasses import dataclass, field
from typing import Any

from loglady import Logger

from glimmer.common import logging
from glimmer.common.change_notifier import ChangeNotifier
from glimmer.common.threading.promise import Promise

from .activity import IActivity
from .activity_context import ActivityKey, ActivityKeyOrName, OnPoppedCallback
from .activity_handle import ActivityHandle
from .activity_introspection import ActivityDefinition
from .activity_state import ActivitySummary

type CallSoon = Callable[[Callable[[], Any]], Promise[Any]]


@dataclass(kw_only=True, slots=True)
class ActivitiesManager(ChangeNotifier):
    """Used by `Application` to keep track of `IActivity`s and associated `ActivityHandle`s."""

    call_soon_: CallSoon = field(repr=False)

    counter: int = field(default=0, init=False, repr=False)
    log: Logger = field(
        init=False,
        repr=False,
        compare=False,
        default_factory=lambda: logging.bind(prefix="framework.activities"),
    )

    _stack: _ActivityStack = field(default_factory=lambda: _ActivityStack(), init=False, repr=False)

    @property
    def summaries(self) -> dict[str, ActivitySummary]:
        return {str(item.key): item.summary for item in self._stack}

    @property
    def top(self) -> ActivityHandle | None:
        return self._stack.top

    def has(self, key_or_name: ActivityKeyOrName) -> bool:
        return key_or_name in self._stack

    def get(self, key_or_name: ActivityKeyOrName) -> ActivityHandle:
        return self._stack[key_or_name]

    def push(self, activity: IActivity, *, on_popped: OnPoppedCallback | None = None) -> ActivityHandle:
        handle = self.create(activity, on_popped=on_popped)
        self._push(handle, pause_previous=True)
        return handle

    def pop(self, *, value: Any = None) -> None:
        self._pop(start_next=True, value=value)

    def replace(
        self, activity: IActivity, *, value: Any = None, on_popped: OnPoppedCallback | None = None
    ) -> ActivityHandle:
        self._pop(start_next=False, value=value)
        handle = self.create(activity, on_popped=on_popped)
        self._push(handle, pause_previous=False)
        return handle

    #
    # Internals
    #

    def create(self, activity: IActivity, *, on_popped: OnPoppedCallback | None = None) -> ActivityHandle:
        self.counter += 1

        definition = ActivityDefinition.create(activity)
        key = self._stack.path / definition.name

        handle = ActivityHandle(
            manager=self,
            id=self.counter,
            key=key,
            activity=activity,
            on_popped=on_popped,
        )

        handle.add_listener(self.notify_listeners)

        self.log.info(f"created {handle.key}")

        return handle

    def _push(self, new: ActivityHandle, *, pause_previous: bool):
        previous = self._stack.peek_and_push(new)

        if previous is not None:
            if pause_previous:
                self.log.debug(f"top was {previous.key}, pausing...")
                previous.pause()
            else:
                self.log.debug(f"top was {previous.key}, not pausing")

        self.log.debug(f"top is {new.key}, starting...")
        new.start()

    def _pop(self, *, value: Any = None, start_next: bool):
        popped, peeked = self._stack.pop_and_peek()

        if popped is None:
            return

        self.log.success(f"popped {popped.key}, stopping...")
        popped.stop(value)

        if peeked is None:
            self.log.debug("no activities remain")
            return

        if not start_next:
            self.log.debug(f"top is {peeked.key}, not starting")
            return

        self.log.debug(f"top is {peeked.key}, starting...")
        peeked.start()


@dataclass(kw_only=True, slots=True, frozen=True)
class _ActivityStack:
    items: list[ActivityHandle] = field(default_factory=list, init=False)
    by_key: dict[ActivityKey, ActivityHandle] = field(default_factory=dict, init=False, repr=False)
    by_name: dict[str, dict[ActivityKey, ActivityHandle]] = field(
        default_factory=lambda: defaultdict(dict), init=False, repr=False
    )

    def push(self, handle: ActivityHandle):
        self.items.append(handle)
        self.by_key[handle.key] = handle
        self.by_name[handle.name][handle.key] = handle

    def peek_and_push(self, handle: ActivityHandle) -> ActivityHandle | None:
        peeked = self.top
        self.push(handle)
        return peeked

    def pop(self) -> ActivityHandle | None:
        if not self.items:
            return None

        handle = self.items.pop()

        del self.by_key[handle.key]
        del self.by_name[handle.name][handle.key]
        if not self.by_name[handle.name]:
            del self.by_name[handle.name]

        return handle

    def pop_and_peek(self) -> tuple[ActivityHandle | None, ActivityHandle | None]:
        popped = self.pop()

        if popped is None:
            return None, None

        return popped, self.top

    @property
    def top(self) -> ActivityHandle | None:
        if not self.items:
            return None
        return self.items[-1]

    @property
    def path(self) -> ActivityKey:
        return top.key if (top := self.top) else ActivityKey("/")

    def __bool__(self) -> bool:
        return bool(self.items)

    def __iter__(self) -> Generator[ActivityHandle]:
        yield from reversed(self.items)

    def __getitem__(self, key_or_name: ActivityKeyOrName) -> ActivityHandle:
        key = ActivityKey(key_or_name)

        with suppress(KeyError):
            return self.by_key[key]

        name = str(key_or_name)

        with suppress(KeyError, StopIteration):
            return next(reversed(self.by_name[name].values()))

        msg = f"{key} not found in stack {self.path}"
        raise KeyError(msg)

    def __contains__(self, key: ActivityKeyOrName) -> bool:
        return key in self.by_key or key in self.by_name
