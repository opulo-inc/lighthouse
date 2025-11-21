# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Small helpers for state machines"""

from __future__ import annotations

import enum
from collections.abc import Iterable, Sequence
from types import EllipsisType
from typing import Self


class InvalidStateError(Exception):
    pass


class StateEnum(enum.StrEnum):
    def assert_in(self, *valid_states: Self):
        return assert_in(self, *valid_states)

    def transition(
        self,
        source: Self | Iterable[Self] | EllipsisType,
        destination: Self,
        predicates: TransitionPredicates | None = None,
    ) -> Self:
        return transition(self, source, destination, predicates=predicates)


def assert_in[T: enum.StrEnum](state: T, *valid_states: T):
    if state not in valid_states:
        msg = f"Expected {state} to be one of {', '.join(valid_states)}"
        raise InvalidStateError(msg)


type TransitionPredicate = tuple[bool, str]
type TransitionPredicates = TransitionPredicate | Sequence[TransitionPredicate]


def assert_predicates(source: str, destination: str, predicates: TransitionPredicates | None):
    if not predicates:
        return

    match predicates:
        case (bool(), str()):
            predicates_ = (predicates,)
        case _:
            predicates_ = predicates

    for predicate, msg in predicates_:
        if predicate:
            continue

        msg_ = f"Can not transition from {source} to {destination}, predicate failed: {msg}"
        raise InvalidStateError(msg_)


def transition[T: enum.StrEnum](
    value: T,
    source: T | Iterable[T] | EllipsisType,
    destination: T,
    predicates: TransitionPredicates | None = None,
):
    if isinstance(source, enum.StrEnum):
        source = (source,)

    if source is not ...:
        assert_in(value, *source)

    assert_predicates(value, destination, predicates)

    return destination
