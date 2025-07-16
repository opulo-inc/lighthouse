# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
from unittest import mock

import pytest

from .promise import (
    CancelledError,
    InvalidStateError,
    Promise,
    disable_raise_on_callback_errors,
    enable_raise_on_callback_errors,
)


@pytest.fixture(scope="module", autouse=True)
def _setup_callback_errors():  # type: ignore
    enable_raise_on_callback_errors()
    yield
    disable_raise_on_callback_errors()


def test_initial_state():
    p = Promise()
    assert p.pending
    assert not p.settled
    assert not p.cancelled
    assert not p.fulfilled
    assert not p.rejected


def test_cancel():
    p = Promise()

    assert p.cancel()

    assert p.settled
    assert p.cancelled
    assert not p.fulfilled
    assert not p.rejected
    assert not p.pending

    with pytest.raises(CancelledError):
        p.result()

    assert not p.cancel()

    with pytest.raises(InvalidStateError):
        p.resolve(value=True)

    with pytest.raises(InvalidStateError):
        p.reject(value=True)


def test_resolve():
    p = Promise()

    p.resolve(value=42)

    assert p.settled
    assert not p.cancelled
    assert p.fulfilled
    assert not p.rejected
    assert not p.pending

    assert p.result() == 42

    assert not p.cancel()

    with pytest.raises(InvalidStateError):
        p.resolve(value=True)

    with pytest.raises(InvalidStateError):
        p.reject(value=True)


def test_reject():
    p = Promise()

    p.reject(RuntimeError("oh, no!"))

    assert p.settled
    assert not p.cancelled
    assert not p.fulfilled
    assert p.rejected
    assert not p.pending

    with pytest.raises(RuntimeError) as e:
        p.result()

    assert e.match("oh, no!")

    assert not p.cancel()

    with pytest.raises(InvalidStateError):
        p.resolve(value=True)

    with pytest.raises(InvalidStateError):
        p.reject(value=True)


@pytest.mark.parametrize(
    "method",
    [
        "resolve",
        "reject",
        "cancel",
    ],
)
def test_settled_callbacks(method):
    p = Promise()
    cb1 = mock.Mock()

    p.add_settled_callback(cb1)

    assert not cb1.called

    getattr(p, method)(42)

    cb1.assert_called_once_with(p)


@pytest.mark.asyncio
async def test_await_resolve():
    p = Promise()

    p.resolve(42)

    assert (await p) == 42


@pytest.mark.asyncio
async def test_await_reject():
    p = Promise()

    p.reject(RuntimeError("oh, no!"))

    with pytest.raises(RuntimeError) as e:
        await p.result()

    assert e.match("oh, no!")


@pytest.mark.asyncio
async def test_await_cancelled():
    p = Promise()

    assert p.cancel("oh, no!")

    with pytest.raises(CancelledError) as e:
        await p.result()

    assert e.match("oh, no!")


@pytest.mark.asyncio
async def test_chain_future():
    loop = asyncio.get_running_loop()

    def entangle():
        f = loop.create_future()
        p = Promise()
        p.chain_future(f)
        return p, f

    p, f = entangle()
    assert not f.done()
    p.resolve(42)
    await asyncio.sleep(0)
    assert f.done()
    assert f.result() == 42

    p, f = entangle()
    p.reject(RuntimeError())
    await asyncio.sleep(0)
    assert f.done()
    assert f.exception()

    p, f = entangle()
    assert p.cancel("oh, no!")
    await asyncio.sleep(0)
    assert f.done()
    assert f.cancelled()

    # Cancelling the future should also cancel the promise.
    p, f = entangle()
    assert f.cancel()
    await asyncio.sleep(0)
    assert p.cancelled

    # But not if it's already settled.
    p, f = entangle()
    p.resolve(42)
    assert f.cancel()
    await asyncio.sleep(0)
    assert not p.cancelled
    assert p.fulfilled
    assert p.result() == 42


def test_all_settled():
    # Trivial case: empty list of promises
    pn = Promise.all_settled()
    assert pn.settled
    assert len(pn.value) == 0

    # Optimized case: all promises already resolved
    p1 = Promise()
    p2 = Promise()
    p3 = Promise()
    p1.resolve(42)
    p2.reject(ValueError())
    _ = p3.cancel()

    pn = Promise.all_settled(p1, p2, p3)
    assert pn.fulfilled
    assert pn.result() == [p1, p2, p3]

    # Three promises - one fulfilled, one rejected, one cancelled.
    p1 = Promise()
    p2 = Promise()
    p3 = Promise()
    pn = Promise.all_settled(p1, p2, p3)

    assert not pn.settled

    p1.resolve(42)
    assert not pn.settled

    p2.reject(ValueError())
    assert not pn.settled

    _ = p3.cancel()

    assert pn.fulfilled
    assert pn.result() == [p1, p2, p3]


def test_all():
    # Trivial case: empty list of promises
    pn = Promise.all()
    assert pn.settled
    assert len(pn.value) == 0

    # Trivial case: one promise
    p0 = Promise()
    pn = Promise.all(p0)
    assert pn is p0

    # Case 1: two promises, both fulfill. Result should be the two promises.
    p1 = Promise()
    p2 = Promise()
    pn = Promise.all(p1, p2)

    assert not pn.settled

    p1.resolve(42)
    assert not pn.settled

    p2.resolve(43)
    assert pn.fulfilled
    assert pn.result() == [42, 43]

    # Case 2: three promises, one fulfills but the other two reject. Result
    # should be the error for the first rejected promise.
    p1 = Promise()
    p2 = Promise()
    p3 = Promise()
    pn = Promise.all(p1, p2, p3)

    assert not pn.settled

    p1.resolve(42)
    err = ValueError()
    p2.reject(err)
    p3.reject(RuntimeError())

    assert pn.rejected
    assert pn.value == err

    # Case 3: three promises, first two fulfills but the last one rejects. Result
    # should be the error for very last one.
    p1 = Promise()
    p2 = Promise()
    p3 = Promise()
    pn = Promise.all(p1, p2, p3)

    assert not pn.settled

    p1.resolve(42)
    assert not pn.settled
    p2.resolve(43)
    assert not pn.settled
    err = ValueError()
    p3.reject(err)

    assert pn.rejected
    assert pn.value == err


def test_race():
    # Trivial case: empty list of promises
    pn = Promise.race()
    assert pn.settled
    assert pn.value is None

    # Trivial case: one promise
    p0 = Promise()
    pn = Promise.race(p0)
    assert pn is p0

    # Two promises, the second one resolves first.
    p1 = Promise()
    p2 = Promise()
    pn = Promise.race(p1, p2)

    assert not pn.settled

    p2.resolve(42)

    assert pn.fulfilled
    assert pn.value == 42

    # Resolve the slower promise now, this shouldn't cause the destination
    # promise to change.
    p1.resolve(43)

    assert pn.fulfilled
    assert pn.value == 42


def test_from_value():
    assert Promise.from_value("hello").value == "hello"


def test_from_error():
    err = ValueError("oops")
    assert Promise.from_error(err).error == err


def test_from_callable():
    def returns_value(val: str):
        return val

    def raises_error(val: str):
        raise RuntimeError(val)

    p1 = Promise.from_callable(returns_value, "hello")
    assert p1.result() == "hello"

    p2 = Promise.from_callable(raises_error, "oh no")
    assert p2.rejected
    assert p2.error
    assert p2.error.args[0] == "oh no"
