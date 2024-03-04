# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import asyncio
from unittest import mock

import pytest

from glimmer.deferred.promise import CancelledError, InvalidStateError, Promise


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
    cb2 = mock.Mock(side_effect=RuntimeError())

    p.add_settled_callback(cb1)
    p.add_settled_callback(cb2)

    assert not cb1.called
    assert not cb2.called

    getattr(p, method)(42)

    cb1.assert_called_once_with(p)
    cb2.assert_called_once_with(p)


@pytest.mark.asyncio()
async def test_await_resolve():
    p = Promise()

    p.resolve(42)

    assert (await p) == 42


@pytest.mark.asyncio()
async def test_await_reject():
    p = Promise()

    p.reject(RuntimeError("oh, no!"))

    with pytest.raises(RuntimeError) as e:
        await p.result()

    assert e.match("oh, no!")


@pytest.mark.asyncio()
async def test_await_cancelled():
    p = Promise()

    assert p.cancel("oh, no!")

    with pytest.raises(CancelledError) as e:
        await p.result()

    assert e.match("oh, no!")


@pytest.mark.asyncio()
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
