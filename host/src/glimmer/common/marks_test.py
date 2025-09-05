# Copyright (c) 2025 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/


import dataclasses
from collections.abc import Callable
from typing import Final, assert_type

import pytest

from . import marks

MARK_NAME: Final[str] = "::mark"
MARK2_NAME: Final[str] = "::mark2"


@pytest.fixture(scope="function", autouse=True)
def cleanup():
    try:
        yield
    finally:
        marks.clear(MARK_NAME)
        marks.clear(MARK2_NAME)


def test_mark_basics():
    def target():
        pass

    assert marks.get_marks(target) == {}

    marks.add_mark(target, MARK_NAME)

    assert list(marks.get_marks(target).keys()) == [
        MARK_NAME,
    ]

    assert list(marks.get_targets(MARK_NAME)) == [target]

    m = marks.get_mark(target, MARK_NAME)
    assert m is not None
    assert m.name == MARK_NAME
    assert m.args == ()
    assert m.kwargs == {}

    # Adding the same mark should overwrite the previous one.
    marks.add_mark(target, MARK_NAME, 1, 2, three="four")

    m = marks.get_mark(target, MARK_NAME)
    assert m is not None
    assert m.name == MARK_NAME
    assert m.args == (1, 2)
    assert m.kwargs == dict(three="four")


def test_mark_decorator():
    dd = marks.create(MARK_NAME)

    @dd
    def bare(a: int, /) -> int:
        return a

    @dd()
    def withemptyargs(a: int, /) -> int:
        return a

    @dd(1, 2, three="four")
    def withargs(a: int, /) -> int:
        return a

    assert marks.get_mark(bare, MARK_NAME) == marks.Mark(name=MARK_NAME, args=(), kwargs={})
    assert marks.get_mark(withemptyargs, MARK_NAME) == marks.Mark(name=MARK_NAME, args=(), kwargs={})
    assert marks.get_mark(withargs, MARK_NAME) == marks.Mark(name=MARK_NAME, args=(1, 2), kwargs=dict(three="four"))

    assert_type(bare, Callable[[int], int])
    assert_type(withemptyargs, Callable[[int], int])
    assert_type(withargs, Callable[[int], int])


def test_mark_decorator_on_class():
    dd = marks.create(MARK_NAME)

    @dd
    class Bare:
        pass

    @dd()
    class WithEmptyArgs:
        pass

    @dd(1, 2, three="four")
    class WithArgs:
        pass

    assert marks.get_mark(Bare, MARK_NAME) == marks.Mark(name=MARK_NAME, args=(), kwargs={})
    assert marks.get_mark(WithEmptyArgs, MARK_NAME) == marks.Mark(name=MARK_NAME, args=(), kwargs={})
    assert marks.get_mark(WithArgs, MARK_NAME) == marks.Mark(name=MARK_NAME, args=(1, 2), kwargs=dict(three="four"))

    assert_type(Bare(), Bare)
    assert_type(WithEmptyArgs(), WithEmptyArgs)
    assert_type(WithArgs(), WithArgs)


def test_mark_decorator_on_class_methods():
    dd = marks.create(MARK_NAME)

    class Example:
        @dd
        def bare(self, a: int, /) -> int:
            return a

        @dd()
        def withemptyargs(self, a: int, /) -> int:
            return a

        @dd(1, 2, three="four")
        def withargs(self, a: int, /) -> int:
            return a

    # Class methods
    assert marks.get_mark(Example.bare, MARK_NAME) == marks.Mark(name=MARK_NAME, args=(), kwargs={})
    assert marks.get_mark(Example.withemptyargs, MARK_NAME) == marks.Mark(name=MARK_NAME, args=(), kwargs={})
    assert marks.get_mark(Example.withargs, MARK_NAME) == marks.Mark(
        name=MARK_NAME, args=(1, 2), kwargs=dict(three="four")
    )

    # Instance methods
    instance = Example()
    assert marks.get_mark(instance.bare, MARK_NAME) == marks.get_mark(Example.bare, MARK_NAME)
    assert marks.get_mark(instance.withemptyargs, MARK_NAME) == marks.get_mark(Example.withemptyargs, MARK_NAME)
    assert marks.get_mark(instance.withargs, MARK_NAME) == marks.get_mark(Example.withargs, MARK_NAME)


def test_mark_on_replaced_class():
    # Dataclasses with slots=True are **replaced** by a different, generated class. This ensures that marks are carried
    # forward- which should be the case, as dataclasses doesn't *recreate* the methods, it just attaches them to the
    # new class.

    cc = marks.create(MARK_NAME)
    dd = marks.create(MARK2_NAME)

    @cc
    @dataclasses.dataclass(slots=True)
    class Example:
        a: int = 42

        @dd
        def bare(self, a: int, /) -> int:
            return a

        @dd()
        def withemptyargs(self, a: int, /) -> int:
            return a

        @dd(1, 2, three="four")
        def withargs(self, a: int, /) -> int:
            return a

    assert hasattr(Example, "__slots__")
    assert len(cc.targets()) == 1
    assert next(iter(cc.targets())) is Example
    assert len(dd.targets()) == 3
