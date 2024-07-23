# Copyright (c) 2024 Opulo, Inc
# Published under the Mozilla Public License
# Full text available at: https://www.mozilla.org/en-US/MPL/

import pytest

from glimmer.common.threading.promise import Promise

from .deferred import SequentialDispatcher, promise_for


class CallableStub:
    def __init__(self):
        super().__init__()
        self.calls = []

    def __call__(self, *args, **kwargs):
        self.calls.append((args, kwargs))
        return len(self.calls)


def test_basic():
    disp = SequentialDispatcher()
    stub = CallableStub()

    p1 = disp.defer(stub, 1, b=10)
    p2 = disp.defer(stub, 2, b=20)
    p3 = disp.defer(stub, 3, b=30)

    assert len(stub.calls) == 0
    assert p1.pending
    assert p2.pending
    assert p3.pending

    disp.dispatch_one()

    assert len(stub.calls) == 1
    assert stub.calls[0] == ((1,), dict(b=10))

    assert p1.settled
    assert p1.result() == 1
    assert p2.pending
    assert p3.pending

    disp.dispatch_one()
    disp.dispatch_one()

    assert len(stub.calls) == 3
    assert stub.calls[1] == ((2,), dict(b=20))
    assert stub.calls[2] == ((3,), dict(b=30))

    assert p2.result() == 2
    assert p3.result() == 3


def test_with_exception():
    disp = SequentialDispatcher()

    def fn():
        msg = "oh, no!"
        raise RuntimeError(msg)

    p = disp.defer(fn)

    disp.dispatch_one()

    with pytest.raises(RuntimeError, match="oh, no!"):
        assert p.result()


def test_recursive_call():
    # This test checks that calling defer() from within a call that's already
    # running inside of defer() doesn't deadlock.

    disp = SequentialDispatcher()

    def fn_inner():
        return "okay"

    def fn_outer():
        return disp.defer(fn_inner).result()

    p = disp.defer(fn_outer)

    disp.dispatch_one()

    assert p.result() == "okay"


def test_non_recursive_call():
    # This test checks that the code that prevents recursive calls on a single
    # dispatcher does not prevent concurrent calls between two dispatchers.

    disp1 = SequentialDispatcher()
    disp2 = SequentialDispatcher()

    def fn_inner():
        return "okay"

    def fn_outer():
        return disp2.defer(fn_inner)

    outer_p = disp1.defer(fn_outer)
    disp1.dispatch_one()

    inner_p = outer_p.result()
    assert isinstance(inner_p, Promise)
    assert not inner_p.settled

    disp2.dispatch_one()
    assert inner_p.result() == "okay"


def test_wrap():
    disp = SequentialDispatcher()

    def hello(name: str) -> str:
        return f"Hello, {name}"

    fn = disp.wrap(hello)

    assert fn.__name__ == hello.__name__
    assert fn.__qualname__ == hello.__qualname__
    assert fn.__module__ == hello.__module__
    assert fn.__annotations__ == hello.__annotations__

    p1 = fn.promise("George")
    disp.dispatch_one()
    assert p1.result() == "Hello, George"


class ProxiedStub:
    def __init__(self):
        super().__init__()

    def hello(self, name: str):
        return name

    def raises(self):
        msg = "oh, no!"
        raise ValueError(msg)

    def _not_wrapped(self):
        return "ok"


def test_proxy():
    disp = SequentialDispatcher()
    stub = ProxiedStub()
    prox = disp.proxy(stub)

    p1 = promise_for(prox.hello, name="George")
    disp.dispatch_one()
    assert p1.result() == "George"

    p2 = promise_for(prox.raises)
    disp.dispatch_one()
    with pytest.raises(ValueError, match="oh, no!"):
        assert p2.result()

    assert prox._not_wrapped() == "ok"  # type: ignore[reportPrivateUsage]
