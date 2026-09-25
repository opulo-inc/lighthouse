# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

"""Helpers for creating *stubs* for `typing.Protocol` types.

These provide a slightly more strict and typesafe wrapper over `unittest.mock`, ensuring that only members specified by
the protocol can be mocked.
"""

from __future__ import annotations

from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from typing import Any, Final, cast, get_protocol_members
from unittest import mock

UNSTUBBED: Final = object()


class StubNotImplementedError(NotImplementedError):
    """Raised when a Protocol's method has not be explicitly stubbed"""

    pass


def create[T](protocol: type[T]) -> T:
    """Given a `typing.Protocol`, produces a mock that adheres to the interface and allows for stubbing out protocol
    members.

    By default, all protocol methods will raise `StubNotImplemented`. They can be setup via `method()`.
    """
    callable_members = set()
    non_callable_members = dict()
    for member in get_protocol_members(protocol):
        value = getattr(protocol, member, UNSTUBBED)
        if callable(value):
            callable_members.add(member)
        else:
            non_callable_members[member] = value

    # HACK: Create a subclass of the protocol that fills in all fields, allowing autospec to properly wire them up.
    protocolsubclass = type(f"{protocol.__name__}Stub", (protocol,), non_callable_members)

    stub: mock.MagicMock = mock.create_autospec(
        protocolsubclass,
        spec_set=True,
        instance=True,
    )

    # Set defaults for all non-callable members to either the class default or UNSTUBBED, preventing mock from spawning
    # new magicmocks for attributes
    stub.configure_mock(**non_callable_members)

    # Set defaults for all callable protocol members to raise StubNotImplemented, causing early exceptions instead of
    # returning a new MagicMock and continuing in an unknown state.
    for member in callable_members:
        msg = f"No return_value or side_effect for {protocol.__qualname__}.__call__"

        if member == "__call__":
            stub.side_effect = StubNotImplementedError(msg)
        else:
            getattr(stub, member).side_effect = StubNotImplementedError(msg)

    return cast(T, stub)


def of(stub: Any) -> mock.MagicMock:
    if not isinstance(stub, mock.MagicMock):
        raise TypeError()
    return stub


def method[**P, R](
    stub: Callable[P, R],
) -> StubMethod[P, R]:
    return StubMethod(_mock=of(stub))


type SideEffect[**P, R] = BaseException | Callable[P, R] | Iterable[BaseException | R]
call = mock.call
type Call = mock._Call  # pyright: ignore[reportPrivateUsage]
ANY = mock.ANY


@dataclass(kw_only=True)
class StubMethod[**P, R]:
    _mock: mock.MagicMock

    @property
    def mock(self) -> mock.MagicMock:
        return self._mock

    @property
    def return_value(self) -> R:
        return self.mock.return_value

    @return_value.setter
    def return_value(self, value: R):
        _remove_default_behavior(self.mock)
        self.mock.return_value = value
        self.mock.side_effect = None

    @property
    def side_effect(self) -> SideEffect[P, R] | None:
        return self.mock.side_effect

    @side_effect.setter
    def side_effect(self, value: SideEffect[P, R] | None):
        _remove_default_behavior(self.mock)
        self.mock.return_value = UNSTUBBED
        self.mock.side_effect = value

    @property
    def was_called(self) -> bool:
        return self.mock.called

    @property
    def call_count(self) -> int:
        return self.mock.call_count

    @property
    def last_call(self) -> Call:
        return self.mock.call_args

    @property
    def calls(self) -> Sequence[Call]:
        return self.mock.call_args_list

    def reset(self):
        self.mock.reset()


def _remove_default_behavior(stub: mock.MagicMock):
    if stub.side_effect is StubNotImplementedError or isinstance(stub.side_effect, StubNotImplementedError):
        stub.side_effect = None
